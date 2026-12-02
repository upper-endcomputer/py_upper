# 中文维护说明：执行 Cython 转换、原生编译和应用暂存；缓存键覆盖内容输入，依赖文件用于跟踪外部声明。
# 注释规范：docs/COMMENTING_GUIDE.md；修改行为时同步更新边界回归。
"""Application build: Cython generation, target extension compilation and staging."""
from __future__ import annotations

from .runtime import resolve_target_python

from .diagnostics import redact

from .fs import unlink_missing

import concurrent.futures
import fnmatch
import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

from .fs import sha256, _is_current, _mark_current

from .config import (
    app_dir, build_dir, BUNDLE_DIR, Target, build_jobs, cython_config,
    cython_merge_mode, incremental_build_enabled, pip_transfer_args,
    require_local_python, staging_dir,
)
from .fs import copy_file_contents, copy_tree_contents
from .toolchain import windows_import_library, resolve_toolchain


CYTHON_REQUIREMENT = "Cython"

# Cache schemas. Each names the exact recipe that produced an artifact, so
# bumping one discards every output it describes. Without that, a cache written
# by an older tool would keep answering a question the tool no longer asks.
CYTHON_CACHE_SCHEMA = "builder-cython-2"
NATIVE_CACHE_SCHEMA = "builder-native-1"
MERGED_CACHE_SCHEMA = "builder-merged-native-1"

# Cython emits one module entry point named after the source module's basename.
# Linking several units into one image would collide on that name, so every
# generated unit is rewritten to a unique ``PyInit_builder_...`` symbol before
# the compiler sees it. The U variant is the spelling CPython uses for
# non-ASCII module names.
_PYINIT_RE = re.compile(r"(?<![A-Za-z0-9_])(PyInitU?_[A-Za-z0-9_]+)(?![A-Za-z0-9_])")


def _run(cmd: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    """打印并执行构建命令；非零退出转为包含命令和退出码的 RuntimeError。"""
    print("+", redact(" ".join(str(x) for x in cmd)))
    try:
        subprocess.run(cmd, cwd=cwd, env=env, check=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(redact(f"Command failed ({exc.returncode}): {' '.join(map(str, cmd))}")) from exc


def _run_parallel(tasks: list[tuple[list[str], Path | None, dict[str, str] | None]]) -> None:
    """并行执行独立编译任务并等待全部结果；有失败时向上层报告。

Run independent Cython/compiler invocations concurrently.

    Every module is translated and compiled by its own process and that process
    is CPU-bound, so a sequential build costs the sum of every file. The
    invocations share no state, so they are dispatched to a thread pool; the
    threads only wait on child processes, which is enough to overlap the work.
    """
    if not tasks:
        return
    workers = min(len(tasks), build_jobs())
    if workers <= 1:
        for cmd, cwd, env in tasks:
            _run(cmd, cwd=cwd, env=env)
        return
    failures: list[BaseException] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_run, cmd, cwd=cwd, env=env) for cmd, cwd, env in tasks]
        # Drain every future before reporting: a failure must not leave orphan
        # compilers running behind a raised exception.
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
            except BaseException as exc:  # noqa: BLE001 - re-raised below
                failures.append(exc)
    if failures:
        raise failures[0]


def module_name(path: Path) -> str:
    """把应用 src 下源码的相对路径转换为 Python 模块名。

The import name of a source file.

    A package marker names its package: ``pkg/__init__.py`` is ``pkg``, not
    ``pkg.__init__``. Selection patterns therefore match what application code
    imports, and the compiler still gets the package marker as a source file.
    """
    parts = list(path.relative_to(app_dir() / "src").with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def extension_name(path: Path) -> str:
    """生成 setuptools 的点分扩展名；包标记保留 __init__，确保生成目录与初始化符号一致。

The setuptools extension name for a source file.

    ``pkg/__init__.py`` has to stay ``pkg.__init__`` here: setuptools derives
    the output path from the dotted name, and the package loader looks for
    ``pkg/__init__<suffix>`` with a ``PyInit___init__`` entry point.
    """
    return ".".join(path.relative_to(app_dir() / "src").with_suffix("").parts)


def selected_sources() -> list[Path]:
    """按配置的包含和排除规则选择应用源码。"""
    cfg = cython_config()
    include = [str(x) for x in cfg.get("include", ["*"])]
    exclude = [str(x) for x in cfg.get("exclude", [])]
    root = app_dir() / "src"
    result: list[Path] = []
    for path in sorted(root.rglob("*.py")):
        name = module_name(path)
        if any(fnmatch.fnmatch(name, pattern) for pattern in include) and not any(fnmatch.fnmatch(name, pattern) for pattern in exclude):
            result.append(path)
    return result


def merged_groups(sources: list[Path], mode: str) -> dict[str, list[Path]]:
    """按 all 或 directory 策略划分叶子模块；包标记保留为源码，调用方负责排除 none 模式。

The same native bundle layout for building and static verification.

    Package markers are deliberately absent: a built-in module is not a
    package, so ``__init__.py`` has to stay a real file for ``from . import`` to
    work. In directory mode, root modules share their own group.
    """
    groups: dict[str, list[Path]] = {}
    for source in sources:
        if source.name == "__init__.py":
            continue
        name = module_name(source)
        if mode == "all":
            group = "_all"
        else:
            group = name.split(".", 1)[0] if "." in name else "_root"
        groups.setdefault(group, []).append(source)
    return {group: sorted(paths, key=module_name) for group, paths in sorted(groups.items())}


def merged_init_symbol(name: str) -> str:
    """生成含模块名摘要的唯一 C 初始化符号，避免同名叶子模块链接冲突。

    A unique C entry point for a module linked into a shared bundle."""
    safe = re.sub(r"[^A-Za-z0-9_]", "_", name)
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:12]
    return f"PyInit_builder_{safe}_{digest}"


def merged_bundle_name(group: str, suffix: str) -> str:
    """拼接组名与目标扩展后缀，生成合并库文件名。"""
    return f"builder_{group}{suffix}"


def merged_bundle_relative(group: str, suffix: str) -> str:
    """返回合并库相对 site-packages 的路径，与 launcher 读取规则一致。"""
    return f"{BUNDLE_DIR}/{merged_bundle_name(group, suffix)}"


def _cython_cache_dir(host_python: Path) -> Path:
    """探测开发解释器主次版本并返回隔离的 Cython 工具缓存目录。"""
    probe = subprocess.run([str(host_python), "-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"], capture_output=True, text=True, check=True)
    version = probe.stdout.strip().replace('.', '_')
    return build_dir() / "host-tools" / f"cython-py{version}"


# 探测必须正常退出：宿主没有 Cython 是预期状态。用裸 import 表达会抛
# ModuleNotFoundError，用非零退出码表达会抛 SystemExit，两者都会被按“未捕获
# 异常”暂停的调试器（debugpy 传播到子进程时）报成用户代码异常。缺失只打印空行，
# 由调用方按空版本处理。
_CYTHON_PROBE = (
    "import importlib.util as util; "
    "spec = util.find_spec('Cython'); "
    "print(__import__('Cython').__version__ if spec else '')"
)


def _cython_version(host_python: Path, env: dict[str, str]) -> str | None:
    """在指定解释器及环境中读取 Cython 元数据版本；探测失败返回 None。

    The probe resolves the module before importing it and always exits with
    status 0, printing an empty line when Cython is absent, so no IDE that
    pauses on raised exceptions can surface the expected missing case.
    """
    probe = subprocess.run(
        [str(host_python), "-c", _CYTHON_PROBE],
        env=env, capture_output=True, text=True, check=False,
    )
    if probe.returncode != 0:
        return None
    return probe.stdout.strip() or None


def _supported_cython(version: str | None) -> bool:
    """判断 Cython 版本字符串是否可识别；不设置版本区间。"""
    if not version:
        return False
    try:
        major, minor = (int(x) for x in version.split(".")[:2])
        return major >= 0 and minor >= 0
    except (ValueError, TypeError):
        return False


def _cython_env(host_python: Path) -> dict[str, str]:
    """优先复用可用宿主 Cython；必要时更新私有缓存并重新验证版本。"""
    base = dict(os.environ)
    installed = _cython_version(host_python, base)
    # A usable host installation needs no cache lookup or extra interpreter
    # probes, and must not be shadowed by an outdated cached installation.
    if _supported_cython(installed):
        return base
    cache = _cython_cache_dir(host_python)
    env = dict(base)
    env["PYTHONPATH"] = str(cache) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    cached = _cython_version(host_python, env) if cache.exists() else None
    if not _supported_cython(cached):
        cache.mkdir(parents=True, exist_ok=True)
        _run([
            str(host_python), "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
            "--upgrade", "--target", str(cache),
        ] + pip_transfer_args() + [CYTHON_REQUIREMENT])
        cached = _cython_version(host_python, env)
        if not _supported_cython(cached):
            raise RuntimeError(
                f"Unable to bootstrap {CYTHON_REQUIREMENT} for {host_python}; cache={cache}\n"
                f"Install it into that interpreter instead: "
                f"{host_python} -m pip install {CYTHON_REQUIREMENT}"
            )
    return env



def cython_output_root() -> Path:
    """返回跨目标共享的 Cython 翻译单元缓存目录。

    Where generated translation units live between builds."""
    return build_dir() / "cache" / "cython"


def native_output_root(target: Target) -> Path:
    """返回目标专属的原生扩展缓存目录。

    Where compiled target extensions live between builds."""
    return build_dir() / "cache" / "native" / target.key


# 缓存同时验证已解析依赖的内容和本地声明名称；外部新增同名声明的遮蔽仍是边界。
def _cython_key(source: Path, cython_version: str, destination: Path | None = None) -> str:
    """构造转换缓存键，包含源内容、声明清单及 depfile 已解析依赖；外部新增遮蔽仍需清缓存。

Conservative key including application declaration dependencies.
    """
    digest = hashlib.sha256()
    digest.update(CYTHON_CACHE_SCHEMA.encode())
    digest.update(b"\0")
    digest.update(cython_version.encode())
    digest.update(b"\0")
    digest.update(str(source.resolve()).encode())
    digest.update(b"\0")
    digest.update(source.read_bytes())
    # Declaration names detect additions/removals that can shadow prior imports.
    # Existing declaration contents are tracked through the compiler depfile.
    has_depfile = destination is not None and Path(str(destination) + ".dep").is_file()
    for dependency in sorted((app_dir() / "src").rglob("*")):
        if dependency.is_file() and dependency.suffix in {".pxd", ".pxi", ".h", ".hpp"}:
            digest.update(str(dependency.relative_to(app_dir())).encode())
            if not has_depfile:
                digest.update(dependency.read_bytes())
    if destination is not None:
        depfile = Path(str(destination) + ".dep")
        if depfile.exists():
            # Cython writes one dependency per continuation line, escaping spaces.
            for line in depfile.read_text(encoding="utf-8").splitlines()[1:]:
                value = line.strip()
                if value.endswith("\\"):
                    value = value[:-1].rstrip()
                value = value.replace("\\ ", " ")
                dependency = (source.parent / value).resolve()
                digest.update(str(dependency).encode())
                digest.update(dependency.read_bytes() if dependency.is_file() else b"missing")
    return digest.hexdigest()


# 编译命令中的路径不代表内容不变，因此额外散列编译器、显式头文件和库输入。
def _command_inputs(cmd, input_cache=None):
    """散列显式编译器、include/library 路径内容；仅命令字符串不能检测同路径文件更新。

Content identity of compiler, include trees and explicit link inputs.
    """
    digest = hashlib.sha256()
    paths = []
    compiler = shutil.which(str(cmd[0])) if cmd else None
    if compiler:
        paths.append(Path(compiler))
    for token in cmd:
        value = str(token)
        if value.startswith(("-I", "-L")):
            paths.append(Path(value[2:]))
        elif Path(value).suffix.lower() in {".h", ".hpp", ".a", ".lib", ".so", ".dylib"}:
            paths.append(Path(value))
    # 缓存仅由一次编译调用持有；下一次构建重新读取公共输入。
    cache = {} if input_cache is None else input_cache
    for path in paths:
        if path not in cache:
            content = hashlib.sha256()
            candidates = sorted(path.rglob("*")) if path.is_dir() else [path]
            for item in candidates:
                if item.is_file():
                    content.update(str(item).encode())
                    content.update(sha256(item).encode())
            cache[path] = content.digest()
        digest.update(cache[path])
    return digest.digest()


def _native_key(cmd: list[str], c_source: Path, artifact: Path, input_cache=None) -> str:
    """组合编译命令、C 源码及显式头文件和库内容，生成单扩展缓存键。

    Identity of one compiled extension.

    The command line already names the compiler, the target architecture, the
    ABI suffix, the SDK include directory and the optimization flags, so it is
    the complete description of the build. Only the C source is replaced by its
    content: the cache must answer for the bytes that are compiled, not for the
    path they happen to sit at.
    """
    digest = hashlib.sha256()
    digest.update(NATIVE_CACHE_SCHEMA.encode())
    digest.update(_command_inputs([token for token in cmd if str(token) != str(artifact)], input_cache))
    digest.update(b"\0")
    digest.update(str(artifact).encode())
    digest.update(b"\0")
    digest.update(sha256(c_source).encode())
    digest.update(b"\0")
    for token in cmd:
        text = str(token)
        if text == str(c_source):
            continue
        digest.update(text.encode())
        digest.update(b"\0")
    return digest.hexdigest()


def _windows_native_key(
    c_source: Path,
    artifact: Path,
    include: Path,
    libdir: Path,
    libraries: list[str],
    suffix: str,
    env: dict[str, str],
    input_cache=None,
) -> str:
    """为 setuptools/MSVC 输入生成缓存键，包含目标库、ABI 及 Windows 工具链环境。

    Identity of one MSVC-built extension.

    Windows compiles through setuptools, whose driver is not observable as a
    command line, so the key names the inputs that driver is given plus the
    identifiers of the MSVC toolset and Windows SDK that turn them into code.
    A new Visual Studio changes code generation, so its identifiers must
    invalidate the cache.
    """
    digest = hashlib.sha256()
    digest.update(NATIVE_CACHE_SCHEMA.encode())
    digest.update(_command_inputs(["cl", "-I" + str(include), "-L" + str(libdir)], input_cache))
    digest.update(b"\0windows\0")
    digest.update(str(artifact).encode())
    digest.update(b"\0")
    digest.update(sha256(c_source).encode())
    digest.update(b"\0")
    digest.update(str(include).encode())
    digest.update(b"\0")
    digest.update(str(libdir).encode())
    digest.update(b"\0")
    digest.update(",".join(libraries).encode())
    digest.update(b"\0")
    digest.update(str(suffix).encode())
    digest.update(b"\0")
    for name in ("VCTOOLSINSTALLDIR", "WindowsSdkDir", "WindowsSDKVersion", "VSCMD_VER", "Platform"):
        digest.update(f"{name}={env.get(name, '')}".encode())
        digest.update(b"\0")
    return digest.hexdigest()


# 生成完成后再按新的 depfile 写入摘要，避免把旧依赖集合标记为当前产物。
def cythonize_to_c(sources: list[Path], host_python: Path) -> dict[Path, Path]:
    """转换失效模块并复用命中产物；转换后按最新依赖文件写入摘要，失败不标记成功。

Generate the C translation unit for every selected source.

    Reuse requires matching source, Cython version, declaration inventory and
    the contents of dependencies emitted by Cython, including external includes.
    """
    root = cython_output_root()
    root.mkdir(parents=True, exist_ok=True)
    if os.environ.get("BUILDER_CYTHON_PYTHON"):
        host_python = Path(os.environ["BUILDER_CYTHON_PYTHON"])
    env = _cython_env(host_python)
    version = _cython_version(host_python, env) or "unknown"
    incremental = incremental_build_enabled()

    outputs: dict[Path, Path] = {}
    pending: list[tuple[Path, Path, str]] = []
    for source in sources:
        rel = source.relative_to(app_dir() / "src")
        destination = root / rel.with_suffix(".c")
        destination.parent.mkdir(parents=True, exist_ok=True)
        key = _cython_key(source, version, destination)
        outputs[source] = destination
        if incremental and _is_current(destination, key):
            continue
        pending.append((source, destination, key))

    if not pending:
        print(f"Cython: {len(sources)} module(s) up to date")
        return outputs

    print(f"Cython: {len(pending)} of {len(sources)} module(s) changed")
    tasks: list[tuple[list[str], Path | None, dict[str, str] | None]] = []
    for source, destination, _ in pending:
        try:
            # A relative output path keeps Cython diagnostics short, but an
            # application can live on a different Windows drive from build/.
            # ntpath.relpath raises across drives, so fall back to the absolute
            # destination instead of failing the build.
            output = os.path.relpath(destination, source.parent)
        except ValueError:
            output = str(destination)
        tasks.append(([str(host_python), "-m", "cython", "--force", "--depfile", "-3", "-o", output, source.name], source.parent, env))
    _run_parallel(tasks)
    for source, destination, key in pending:
        if not destination.exists():
            raise RuntimeError(f"Cython completed but did not generate {destination}")
        _mark_current(destination, _cython_key(source, version, destination))
    return outputs


def _merged_native_key(
    inputs: list[Path],
    artifact: Path,
    cmd: list[str],
    env: dict[str, str] | None = None,
    input_cache=None,
) -> str:
    """把组内全部翻译单元、注册表、链接参数及工具链环境纳入合并库缓存键。

    Identity of one merged extension.

    The bundle is the product of every translation unit, the generated
    registration table and the link command, so every one of those contributes
    content to the key. Paths are not enough: a module can be edited without
    changing its name, and a stale bundle would then keep answering for old
    code.
    """
    digest = hashlib.sha256()
    digest.update(MERGED_CACHE_SCHEMA.encode())
    digest.update(_command_inputs([token for token in cmd if str(token) != str(artifact)], input_cache))
    digest.update(b"\0")
    digest.update(str(artifact).encode())
    digest.update(b"\0")
    for path in inputs:
        digest.update(path.name.encode())
        digest.update(b"\0")
        digest.update(sha256(path).encode())
        digest.update(b"\0")
    for token in cmd:
        digest.update(str(token).encode())
        digest.update(b"\0")
    if env is not None:
        for name in ("VCTOOLSINSTALLDIR", "WindowsSdkDir", "WindowsSDKVersion", "VSCMD_VER", "Platform"):
            digest.update(f"{name}={env.get(name, '')}".encode())
            digest.update(b"\0")
    return digest.hexdigest()


def _c_string(value: str) -> str:
    """转义 C 字符串中的引号和反斜线，供模块注册表生成使用。"""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def merged_register_source(sources: list[Path]) -> str:
    """生成静态 inittab 及导出注册入口；launcher 必须在解释器初始化前调用。

    The translation unit that hands every bundled module to CPython.

    ``PyImport_ExtendInittab`` only accepts names before the interpreter is
    initialized, which is why the launcher loads bundles and calls this symbol
    ahead of ``Py_InitializeFromConfig``. The table is static because CPython
    keeps the pointer for the lifetime of the process.
    """
    declarations = []
    entries = []
    for source in sources:
        name = module_name(source)
        symbol = merged_init_symbol(name)
        declarations.append(f"extern PyObject* {symbol}(void);")
        entries.append(f"    {{(char*){_c_string(name)}, {symbol}}},")
    return "\n".join(
        [
            "#include <Python.h>",
            "",
            *declarations,
            "",
            "static struct _inittab builder_inittab[] = {",
            *entries,
            "    {NULL, NULL},",
            "};",
            "",
            "#if defined(_WIN32)",
            "#define BUILDER_EXPORT __declspec(dllexport)",
            "#else",
            "#define BUILDER_EXPORT __attribute__((visibility(\"default\")))",
            "#endif",
            "",
            "BUILDER_EXPORT int builder_register_modules(void) {",
            "    return PyImport_ExtendInittab(builder_inittab);",
            "}",
            "",
        ]
    )


def _merged_source_dir(target: Target, group: str) -> Path:
    """返回目标及分组专属的改写后 C 源码目录。"""
    return build_dir() / "merged" / target.key / group


# 合并多个翻译单元前改写初始化符号，避免相同 basename 的模块在链接时冲突。
def _renamed_translation_unit(text: str, symbol: str, source: Path) -> str:
    """将唯一 PyInit 符号改写为组内唯一名称；缺失或多个入口时拒绝继续。"""
    found = {match.group(1) for match in _PYINIT_RE.finditer(text)}
    if not found:
        raise RuntimeError(
            f"Cython generated no PyInit entry point in the translation unit for {module_name(source)}"
        )
    if len(found) > 1:
        raise RuntimeError(
            "Cython generated more than one module entry point for "
            f"{module_name(source)}: {', '.join(sorted(found))}"
        )
    return _PYINIT_RE.sub(lambda match: symbol, text)


def prepare_merged_group(
    target: Target,
    group: str,
    sources: list[Path],
    generated: dict[Path, Path],
) -> tuple[list[Path], Path]:
    """复制并改写组内翻译单元，生成注册表并清理过期副本；不改共享 Cython 缓存。

    Write the renamed translation units and the registration table.

    The Cython cache is shared by every layout, so its units are never edited in
    place. Each build materializes a private copy under ``build/merged``; stale
    copies from modules that disappeared are removed so the bundle cannot link
    an old unit.
    """
    directory = _merged_source_dir(target, group)
    directory.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    expected: set[str] = set()
    for index, source in enumerate(sources):
        c_source = generated.get(source)
        if c_source is None or not c_source.is_file():
            raise RuntimeError(f"Cython output missing for {module_name(source)}")
        name = module_name(source)
        destination = directory / f"{index:04d}_{re.sub(r'[^A-Za-z0-9_]', '_', name)}.c"
        text = c_source.read_text(encoding="utf-8")
        destination.write_text(
            _renamed_translation_unit(text, merged_init_symbol(name), source),
            encoding="utf-8",
        )
        expected.add(destination.name)
        written.append(destination)
    for stale in directory.glob("*.c"):
        if stale.name not in expected and stale.name != "register.c":
            stale.unlink()
    register = directory / "register.c"
    register.write_text(merged_register_source(sources), encoding="utf-8")
    return written, register


def _merged_unix_compile_command(
    target: Target,
    target_python,
    tc,
    inputs: list[Path],
    output: Path,
) -> list[str]:
    """为 Linux 共享库或 macOS bundle 生成整组合并命令，使用目标 SDK。"""
    files = [str(path) for path in inputs]
    if target.os == "linux":
        return [
            tc.compiler, "-shared", "-fPIC", "-O2", "-DNDEBUG",
            f"-I{target_python.include_dir}", *files, "-lm", "-o", str(output),
        ]
    if target.os == "macos":
        return [
            tc.compiler, "-bundle", "-undefined", "dynamic_lookup",
            "-fPIC", "-O2", "-DNDEBUG",
            "-arch", target.arch,
            f"-mmacosx-version-min={tc.deployment_target or '11.0'}",
            f"-I{target_python.include_dir}", *files, "-o", str(output),
        ]
    raise RuntimeError("compile_merged_unix_extensions only supports Unix targets")


def _run_merged(cmd: list[str], label: str, env: dict[str, str] | None = None) -> None:
    # A merged link names every translation unit, which can be thousands of
    # characters. Print the group and count instead of a command nobody reads.
    """执行合并编译并输出简短组标签；失败报告退出码。"""
    print("+", redact(label))
    try:
        subprocess.run(cmd, check=True, env=env)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(redact(f"Command failed ({exc.returncode}): {label}")) from exc


def _finish_merged(outputs, pending, root, env=None):
    """统一执行失效合并组，确认输出后落 stamp；平台命令由调用者生成。"""
    if not pending:
        print(f"Compile: {len(outputs)} merged bundle(s) up to date")
        return outputs
    print(f"Compile: {len(pending)} of {len(outputs)} merged bundle(s) changed")
    for cmd, artifact, key, group, count in pending:
        _run_merged(cmd, f"merged {group} ({count} module(s)) -> {artifact.relative_to(root)}", env)
        if not artifact.is_file():
            raise RuntimeError(f"Compiler completed but did not produce {artifact}")
        _mark_current(artifact, key)
    return outputs


def compile_merged_unix_extensions(
    target: Target,
    groups: dict[str, list[Path]],
    generated: dict[Path, Path],
) -> list[Path]:
    """按组缓存并编译 Unix 合并扩展；确认全部产物存在后更新 stamp。"""
    target_python = resolve_target_python(target)
    tc = resolve_toolchain(target)
    root = native_output_root(target)
    bundle_root = root / BUNDLE_DIR
    bundle_root.mkdir(parents=True, exist_ok=True)
    input_cache = {}
    incremental = incremental_build_enabled()
    outputs: list[Path] = []
    pending: list[tuple[list[str], Path, str, str, int]] = []
    for group, sources in groups.items():
        inputs, register = prepare_merged_group(target, group, sources, generated)
        all_inputs = inputs + [register]
        artifact = bundle_root / merged_bundle_name(group, target_python.extension_suffix)
        cmd = _merged_unix_compile_command(target, target_python, tc, all_inputs, artifact)
        key = _merged_native_key(all_inputs, artifact, cmd, input_cache=input_cache)
        outputs.append(artifact)
        if incremental and _is_current(artifact, key):
            continue
        pending.append((cmd, artifact, key, group, len(inputs)))
    return _finish_merged(outputs, pending, root)


def windows_merged_setup_script(
    include: Path,
    libdir: Path,
    libraries: list[str],
    groups: dict[str, list[Path]],
    suffix: str,
) -> str:
    """生成 MSVC 合并驱动，固定目标 ABI 后缀并只导出模块注册入口。

    One setuptools driver that links every merged Windows extension.

    setuptools names an extension after the interpreter that runs the build, so
    the same ``TargetBuildExt`` override the per-module path uses is needed
    here. Each extension carries all translation units of one directory group.
    """
    extension_repr = repr([(f"builder_{group}", [str(path) for path in files]) for group, files in groups.items()])
    return (
        "import os\n"
        "from setuptools import setup, Extension\n"
        "from setuptools.command.build_ext import build_ext as _build_ext\n"
        f"TARGET_INCLUDE={str(include)!r}\n"
        f"TARGET_LIBDIR={str(libdir)!r}\n"
        f"TARGET_LIBRARIES={libraries!r}\n"
        f"TARGET_SUFFIX={suffix!r}\n"
        f"EXTENSIONS={extension_repr}\n"
        "class TargetBuildExt(_build_ext):\n"
        "    def finalize_options(self):\n"
        "        super().finalize_options()\n"
        "        self.include_dirs=[TARGET_INCLUDE]\n"
        "        self.library_dirs=[TARGET_LIBDIR]\n"
        "    def get_ext_fullpath(self, ext_name):\n"
        "        fullname = self.get_ext_fullname(ext_name)\n"
        "        return os.path.join(self.build_lib, *fullname.split('.')) + TARGET_SUFFIX\n"
        "    def get_export_symbols(self, ext):\n"
        "        # A bundle has no PyInit_<bundle> entry point: every translation\n"
        "        # unit was renamed individually and register.c exports the single\n"
        "        # symbol the launcher resolves. MSVC would otherwise add\n"
        "        # /EXPORT:PyInit_<bundle> and fail with LNK2001.\n"
        "        return ['builder_register_modules']\n"
        "extensions=[Extension(n,s,include_dirs=[TARGET_INCLUDE],library_dirs=[TARGET_LIBDIR],libraries=TARGET_LIBRARIES) for n,s in EXTENSIONS]\n"
        "setup(name='py-upper-target-merged',ext_modules=extensions,cmdclass={'build_ext':TargetBuildExt})\n"
    )


def compile_merged_windows_extensions_with_zig(
    target: Target,
    groups: dict[str, list[Path]],
    generated: dict[Path, Path],
    tc,
) -> list[Path]:
    """用 Zig 和目标 import library 构建失效合并组，返回全部缓存或新建产物。"""
    target_python = resolve_target_python(target)
    include, libdir, python_lib = windows_import_library(target_python)
    suffix = target_python.extension_suffix
    root = native_output_root(target)
    bundle_root = root / BUNDLE_DIR
    bundle_root.mkdir(parents=True, exist_ok=True)
    input_cache = {}
    incremental = incremental_build_enabled()
    outputs: list[Path] = []
    pending: list[tuple[list[str], Path, str, str, int]] = []
    compiler_args = list(tc.compiler_args or tc.compiler.split()[1:])
    for group, sources in groups.items():
        inputs, register = prepare_merged_group(target, group, sources, generated)
        all_inputs = inputs + [register]
        artifact = bundle_root / merged_bundle_name(group, suffix)
        cmd = [
            tc.compiler, *compiler_args,
            "-shared", "-O2", "-DNDEBUG",
            f"-I{include}",
            *[str(path) for path in all_inputs],
            f"-L{libdir}",
            "-l" + python_lib,
            "-o", str(artifact),
        ]
        key = _merged_native_key(all_inputs, artifact, cmd, tc.env, input_cache)
        outputs.append(artifact)
        if incremental and _is_current(artifact, key):
            continue
        pending.append((cmd, artifact, key, group, len(inputs)))
    return _finish_merged(outputs, pending, root, tc.env)


def _compile_merged_windows_extensions_msvc(
    target: Target,
    groups: dict[str, list[Path]],
    generated: dict[Path, Path],
    host_python: Path,
    tc_probe=None,
) -> list[Path]:
    """用目标 MSVC 环境驱动 setuptools；仅重建失效组并清理临时 setup 脚本。"""
    target_python = resolve_target_python(target)
    tc = tc_probe or resolve_toolchain(target)
    include, libdir, python_lib = windows_import_library(target_python)
    suffix = target_python.extension_suffix
    root = native_output_root(target)
    bundle_root = root / BUNDLE_DIR
    bundle_root.mkdir(parents=True, exist_ok=True)
    build_root = build_dir() / "native-merged" / target.key
    env = dict(os.environ)
    env.update(tc.env)
    env["BUILDER_TARGET"] = target.key
    env["DISTUTILS_USE_SDK"] = "1"
    env["MSSdk"] = "1"
    input_cache = {}
    incremental = incremental_build_enabled()

    outputs: list[Path] = []
    stale: dict[str, list[Path]] = {}
    keys: dict[str, str] = {}
    for group, sources in groups.items():
        inputs, register = prepare_merged_group(target, group, sources, generated)
        all_inputs = inputs + [register]
        artifact = bundle_root / merged_bundle_name(group, suffix)
        key = _merged_native_key(all_inputs, artifact, [tc.compiler, "-I" + str(include), "-L" + str(libdir), suffix, python_lib], env, input_cache)
        outputs.append(artifact)
        if incremental and _is_current(artifact, key):
            continue
        stale[group] = all_inputs
        keys[group] = key
    if not stale:
        print(f"Compile: {len(outputs)} merged bundle(s) up to date")
        return outputs

    print(f"Compile: {len(stale)} of {len(outputs)} merged bundle(s) changed")
    if build_root.exists():
        shutil.rmtree(build_root)
    build_root.mkdir(parents=True)
    setup = build_dir() / "target-setup" / target.key / "merged_setup.py"
    setup.parent.mkdir(parents=True, exist_ok=True)
    setup.write_text(
        windows_merged_setup_script(include, libdir, [python_lib], stale, suffix),
        encoding="utf-8",
    )
    try:
        _run([str(host_python), str(setup), "build_ext", "--build-lib", str(build_root)], cwd=app_dir(), env=env)
    finally:
        unlink_missing(setup)
    for group, inputs in stale.items():
        expected = build_root / (f"builder_{group}" + suffix)
        if not expected.exists():
            raise RuntimeError(f"Merged target extension missing: {expected}")
        copy_file_contents(expected, bundle_root / merged_bundle_name(group, suffix))
        _mark_current(bundle_root / merged_bundle_name(group, suffix), keys[group])
    return outputs


def build_merged_extensions(
    target: Target,
    groups: dict[str, list[Path]],
    generated: dict[Path, Path],
    host_python: Path,
) -> list[Path]:
    """根据目标平台和已解析工具链选择合并扩展构建路径。"""
    if target.os != "windows":
        return compile_merged_unix_extensions(target, groups, generated)
    tc_probe = resolve_toolchain(target)
    if tc_probe.compiler_args is not None:
        return compile_merged_windows_extensions_with_zig(target, groups, generated, tc_probe)
    return _compile_merged_windows_extensions_msvc(target, groups, generated, host_python, tc_probe)


def windows_setup_script(
    include: Path,
    libdir: Path,
    libraries: list[str],
    generated: dict[Path, Path],
    sources: list[Path],
    suffix: str,
) -> str:
    """生成单模块 MSVC 构建驱动；覆盖宿主默认后缀，保证文件能被目标解释器导入。

    The setuptools driver that compiles the target extensions with MSVC.

    setuptools names an extension after the interpreter that runs the build,
    and on Windows that interpreter is the build host. A 3.13 host compiling
    for a 3.11 runtime would emit utils/paths.cp313-win_amd64.pyd: a name the
    target runtime cannot import, and one the layout check in
    build_target_extensions rejects. TargetBuildExt answers with the target's
    own suffix instead, the same value that names the Unix outputs.
    """
    source_repr = ", ".join(repr(str(generated[p])) for p in sources)
    name_repr = ", ".join(repr(extension_name(p)) for p in sources)
    return (
        "import os\n"
        "from setuptools import setup, Extension\n"
        "from setuptools.command.build_ext import build_ext as _build_ext\n"
        f"TARGET_INCLUDE={str(include)!r}\n"
        f"TARGET_LIBDIR={str(libdir)!r}\n"
        f"TARGET_LIBRARIES={libraries!r}\n"
        f"TARGET_SUFFIX={suffix!r}\n"
        f"SOURCES=[{source_repr}]\n"
        f"NAMES=[{name_repr}]\n"
        "class TargetBuildExt(_build_ext):\n"
        "    def finalize_options(self):\n"
        "        super().finalize_options()\n"
        "        self.include_dirs=[TARGET_INCLUDE]\n"
        "        self.library_dirs=[TARGET_LIBDIR]\n"
        "    def get_ext_fullpath(self, ext_name):\n"
        "        fullname = self.get_ext_fullname(ext_name)\n"
        "        return os.path.join(self.build_lib, *fullname.split('.')) + TARGET_SUFFIX\n"
        "extensions=[Extension(n,[s],include_dirs=[TARGET_INCLUDE],library_dirs=[TARGET_LIBDIR],libraries=TARGET_LIBRARIES) for n,s in zip(NAMES,SOURCES)]\n"
        "setup(name='py-upper-target-native',ext_modules=extensions,cmdclass={'build_ext':TargetBuildExt})\n"
    )


def build_target_extensions(target: Target, sources: list[Path]) -> list[Path]:
    """选择模块粒度并执行转换及编译；合并模式保留包标记源码。"""
    if not sources:
        return []
    host_python = require_local_python()
    mode = cython_merge_mode()
    merge = mode != "none"
    # Package markers cannot become built-in modules: a built-in has no
    # __path__ and ``from . import`` would fail with "'pkg' is not a package".
    # They keep shipping as source files while only the leaves are linked.
    compiled_sources = [source for source in sources if source.name != "__init__.py"] if merge else sources
    if not compiled_sources:
        return []
    generated = cythonize_to_c(compiled_sources, host_python)
    if merge:
        return build_merged_extensions(target, merged_groups(compiled_sources, mode), generated, host_python)
    if target.os != "windows":
        return compile_unix_extensions(target, generated)
    return compile_windows_extensions(target, generated, compiled_sources, host_python)


def compile_windows_extensions(
    target: Target,
    generated: dict[Path, Path],
    sources: list[Path],
    host_python: Path,
) -> list[Path]:
    """解析一次 Windows 工具链，再选择 Zig 或 MSVC 编译实现。"""
    tc_probe = resolve_toolchain(target)
    if tc_probe.compiler_args is not None:
        return compile_windows_extensions_with_zig(target, generated, tc_probe)
    return _compile_windows_extensions_msvc(target, generated, sources, host_python, tc_probe)


def compile_windows_extensions_with_zig(
    target: Target,
    generated: dict[Path, Path],
    tc,
) -> list[Path]:
    """用目标 ABI 和 import library 并行构建失效 Windows 扩展。

    Compile CPython extensions for Windows with the executable Zig toolchain.

    Unlike MSVC this does not need the host setuptools driver: the compiler is
    told the target triple and the import library directly, so the host Python
    version no longer matters for the produced artifacts.
    """
    target_python = resolve_target_python(target)
    include, libdir, python_lib = windows_import_library(target_python)
    suffix = target_python.extension_suffix
    root = native_output_root(target)
    root.mkdir(parents=True, exist_ok=True)
    input_cache = {}
    incremental = incremental_build_enabled()

    outputs: dict[Path, Path] = {}
    stale: list[tuple[Path, Path, list[str]]] = []
    for source, c_source in generated.items():
        rel = source.relative_to(app_dir() / "src").with_suffix("")
        artifact = root.joinpath(*rel.parts[:-1], rel.name + suffix)
        artifact.parent.mkdir(parents=True, exist_ok=True)
        compiler_args = list(tc.compiler_args or tc.compiler.split()[1:])
        zig = tc.compiler
        cmd = [
            zig, *compiler_args,
            "-shared",
            "-O2", "-DNDEBUG",
            f"-I{include}",
            str(c_source),
            f"-L{libdir}",
            "-l" + python_lib,
            "-o", str(artifact),
        ]
        outputs[source] = artifact
        key = _windows_native_key(c_source, artifact, include, libdir, [python_lib], suffix, tc.env, input_cache)
        if incremental and _is_current(artifact, key):
            continue
        stale.append((source, artifact, cmd))

    if not stale:
        print(f"Compile: {len(outputs)} extension(s) up to date")
        return list(outputs.values())

    print(f"Compile: {len(stale)} of {len(outputs)} extension(s) changed")
    keys = [_windows_native_key(generated[source], artifact, include, libdir, [python_lib], suffix, tc.env, input_cache) for source, artifact, _ in stale]
    _run_parallel([(cmd, None, tc.env) for _, _, cmd in stale])
    for (source, artifact, _), key in zip(stale, keys):
        if not artifact.exists():
            raise RuntimeError(f"Zig compiler completed but did not produce {artifact}")
        _mark_current(artifact, key)
    return list(outputs.values())


def _compile_windows_extensions_msvc(
    target: Target,
    generated: dict[Path, Path],
    sources: list[Path],
    host_python: Path,
    tc_probe=None,
) -> list[Path]:
    """通过目标 MSVC 环境构建失效扩展，校验产物后复制到增量缓存。

    Compile the target extensions with MSVC, reusing unchanged outputs.

    MSVC cross-compilation uses setuptools because Visual Studio's import
    library and compiler environment are target-specific. Only the modules
    whose inputs changed are handed to the driver; the rest come from the
    cache, which is what keeps a rebuild proportional to the edit.
    """
    target_python = resolve_target_python(target)
    tc = tc_probe or resolve_toolchain(target)
    include, libdir, python_lib = windows_import_library(target_python)
    suffix = target_python.extension_suffix

    root = native_output_root(target)
    root.mkdir(parents=True, exist_ok=True)
    build_root = build_dir() / "native" / target.key
    env = dict(os.environ)
    env.update(tc.env)
    env["BUILDER_TARGET"] = target.key
    env["DISTUTILS_USE_SDK"] = "1"
    env["MSSdk"] = "1"
    input_cache = {}
    incremental = incremental_build_enabled()

    outputs: dict[Path, Path] = {}
    stale: list[tuple[Path, Path, str]] = []
    for source in sources:
        rel = source.relative_to(app_dir() / "src").with_suffix("")
        artifact = root.joinpath(*rel.parts[:-1], rel.name + suffix)
        artifact.parent.mkdir(parents=True, exist_ok=True)
        key = _windows_native_key(generated[source], artifact, include, libdir, [python_lib], suffix, env, input_cache)
        outputs[source] = artifact
        if incremental and _is_current(artifact, key):
            continue
        stale.append((source, artifact, key))

    if not stale:
        print(f"Compile: {len(sources)} extension(s) up to date")
        return list(outputs.values())

    print(f"Compile: {len(stale)} of {len(sources)} extension(s) changed")
    if build_root.exists():
        shutil.rmtree(build_root)
    build_root.mkdir(parents=True)
    stale_sources = [source for source, _, _ in stale]
    setup = build_dir() / "target-setup" / target.key / "setup.py"
    setup.parent.mkdir(parents=True, exist_ok=True)
    setup.write_text(
        windows_setup_script(include, libdir, [python_lib], {source: generated[source] for source in stale_sources}, stale_sources, suffix),
        encoding="utf-8",
    )
    try:
        _run([str(host_python), str(setup), "build_ext", "--build-lib", str(build_root)], cwd=app_dir(), env=env)
    finally:
        unlink_missing(setup)
    for source, artifact, key in stale:
        expected = build_root.joinpath(*source.relative_to(app_dir() / "src").with_suffix("").parts[:-1], source.stem + suffix)
        if not expected.exists():
            raise RuntimeError(f"Target extension missing: {expected}")
        copy_file_contents(expected, artifact)
        _mark_current(artifact, key)
    return list(outputs.values())


def copy_python_tree(site: Path) -> None:
    """复制应用源码到 staging，拒绝覆盖冲突，并去除缓存及生成 C/C++ 文件。"""
    copy_tree_contents(app_dir() / "src", site, replace=False)
    for cache in list(site.rglob("__pycache__")):
        if cache.is_dir():
            shutil.rmtree(cache)
    for path in list(site.rglob("*.pyc")) + list(site.rglob("*.pyo")) + list(site.rglob("*.c")) + list(site.rglob("*.cpp")):
        unlink_missing(path)


def remove_compiled_source_py(site: Path, sources: list[Path]) -> None:
    """从 staging 删除已编译模块对应的 Python 源码。"""
    for source in sources:
        relative = source.relative_to(app_dir() / "src").with_suffix(".py")
        unlink_missing((site / relative))


def copy_native_outputs(outputs: list[Path], site: Path, target: Target) -> None:
    """保持缓存相对目录结构，把原生扩展复制到 site-packages。"""
    root = native_output_root(target)
    for artifact in outputs:
        copy_file_contents(artifact, site / artifact.relative_to(root))


def strip_packed_extensions(site: Path, files, target: Target) -> None:
    """仅按显式选项 strip 即将入 egg 的扩展；macOS 随后重新 ad-hoc 签名。

    Strip the extensions this build produced before they are packed.

    Only files that are about to go into the egg are touched, and only when
    ``strip_native`` is on. On macOS the strip invalidates the ad-hoc signature
    that Cython's link step produced, so the image is re-signed in place; dyld
    refuses to load a Mach-O whose signature no longer matches.
    """
    from .config import optimize_config

    if not bool(optimize_config().get("strip_native", False)):
        return
    from .native.bundle import _strip_native, ad_hoc_sign

    for name in files:
        if Path(str(name)).suffix.lower() not in {".so", ".pyd", ".dylib"}:
            continue
        path = site / Path(str(name))
        if not path.is_file():
            continue
        _strip_native(path, target)
        if target.os == "macos":
            ad_hoc_sign(path)


def build_python_package(target: Target, trim=None, egg=None, signing_identity=None, *, records=None) -> Path:
    """暂存应用、构建扩展并按配置打包；正式 macOS 扩展在入 egg 前签名。"""
    stage = staging_dir(target)
    if stage.exists():
        shutil.rmtree(stage)
    site = stage / "site-packages"
    site.mkdir(parents=True)

    # Third-party dependencies are resolved/installed exactly once here. They are
    # not Cythonized; only application source modules are compiled below.
    from .wheels import install_wheels
    install_wheels(target, stage, trim, records=records)
    copy_python_tree(site)
    sources = selected_sources()
    outputs = build_target_extensions(target, sources)
    copy_native_outputs(outputs, site, target)
    merge = cython_merge_mode() != "none"
    # The merged layout only replaces leaf modules; package markers stay as
    # source files because CPython cannot make a built-in module a package.
    remove_compiled_source_py(site, [source for source in sources if source.name != "__init__.py"] if merge else sources)
    if egg is not None and egg.enabled:
        # Only the application's own files are packed: third-party wheels stay
        # loose so the native dependency closure can still inspect them, and an
        # application native input that this build did not produce stays put as
        # a closure input. The compiled outputs are named relative to the site
        # tree because that is where they were just copied.
        from .egg import (
            EGG_DIR, EGG_NAME, application_files, build_memimporter, pack_egg,
            remove_packed_files, write_egg_meta,
        )

        # Every extension this build produced belongs in the egg, including
        # merged bundles: the launcher reads the stored bundle entries out of
        # the decrypted archive before Py_Initialize and registers them, so the
        # stage ships no loose copy under site-packages.
        compiled = {
            artifact.relative_to(native_output_root(target)).as_posix()
            for artifact in outputs
        }
        files = application_files(site, compiled)
        # Strip before packing, not after. bundle_native_dependencies runs in a
        # later step and only sees files that are still loose; anything already
        # sealed inside the egg never reached _strip_native, so strip_native had
        # no effect on the application's own extensions. Doing it here also keeps
        # the archive's authentication tag correct, because the bytes are final
        # before the tag is computed.
        strip_packed_extensions(site, files, target)
        if signing_identity and target.os == "macos":
            from .native.signing import sign_macos_files
            sign_macos_files([site / name for name in files], signing_identity)
        pack_egg(site, stage / EGG_DIR / EGG_NAME, files, egg)
        remove_packed_files(site, files)
        write_egg_meta(stage, egg)
        if target.os == "windows" and egg.backend in ("auto", "memory"):
            try:
                build_memimporter(target, site)
            except Exception as exc:
                if egg.backend == "memory":
                    raise
                print(redact(f"warning: _memimporter unavailable ({exc}); egg falls back to extract"))
        print(f"Encrypted egg: {len(files)} application file(s), backend={egg.backend}")
    print(f"Python stage ready: {site}")
    return stage


def _unix_compile_command(target: Target, target_python, tc, c_source: Path, output: Path) -> list[str]:
    """生成单扩展 Unix 编译命令；macOS 使用动态解析 Python 符号的 bundle。"""
    if target.os == "linux":
        return [
            tc.compiler, "-shared", "-fPIC", "-O2", "-DNDEBUG",
            f"-I{target_python.include_dir}", str(c_source), "-lm", "-o", str(output),
        ]
    if target.os == "macos":
        # CPython extensions on macOS are Mach-O bundles that leave the
        # Python C-API symbols unresolved and resolve them from the
        # embedding launcher, which loads the bundled libpython with
        # RTLD_GLOBAL. Linking with `-dynamiclib` would instead require
        # every symbol to be defined at link time and fail with
        # "symbol(s) not found for architecture <arch>".
        return [
            tc.compiler, "-bundle", "-undefined", "dynamic_lookup",
            "-fPIC", "-O2", "-DNDEBUG",
            "-arch", target.arch,
            f"-mmacosx-version-min={tc.deployment_target or '11.0'}",
            f"-I{target_python.include_dir}", str(c_source), "-o", str(output),
        ]
    raise RuntimeError("compile_unix_extensions only supports Unix targets")


def compile_unix_extensions(target: Target, generated: dict[Path, Path]) -> list[Path]:
    """并行编译输入变化的 Unix 扩展；未变化模块直接复用缓存。

    Compile the target extensions with the host compiler, reusing outputs.

    The command line is the complete description of the build, so a module
    whose generated C and flags are unchanged reuses the extension a previous
    build already produced instead of being recompiled.
    """
    target_python = resolve_target_python(target)
    tc = resolve_toolchain(target)
    root = native_output_root(target)
    root.mkdir(parents=True, exist_ok=True)
    input_cache = {}
    incremental = incremental_build_enabled()

    outputs: dict[Path, Path] = {}
    pending: list[tuple[list[str], Path, str]] = []
    for source, c_source in generated.items():
        rel = source.relative_to(app_dir() / "src").with_suffix("")
        artifact = root.joinpath(*rel.parts[:-1], rel.name + target_python.extension_suffix)
        artifact.parent.mkdir(parents=True, exist_ok=True)
        cmd = _unix_compile_command(target, target_python, tc, c_source, artifact)
        key = _native_key(cmd, c_source, artifact, input_cache)
        outputs[source] = artifact
        if incremental and _is_current(artifact, key):
            continue
        pending.append((cmd, artifact, key))

    if not pending:
        print(f"Compile: {len(outputs)} extension(s) up to date")
        return list(outputs.values())

    print(f"Compile: {len(pending)} of {len(outputs)} extension(s) changed")
    _run_parallel([(cmd, None, None) for cmd, _, _ in pending])
    for _, artifact, key in pending:
        # A stubbed runner produces no file; a real compiler always does. Only a
        # real output is worth remembering.
        if artifact.is_file():
            _mark_current(artifact, key)
    return list(outputs.values())
