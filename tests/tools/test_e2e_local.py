#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_e2e_local.py
@时间    :2026/09/30 22:39:28
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证本机 runtime 与 wheel 的完整打包及迁移启动。
'''

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from builder.config import RuntimeSpec, TargetPython, wheel_platforms, host_target, tomllib
from builder.manifest import build_manifest, write_manifest
from builder.native.bundle import ad_hoc_sign
from builder.native.deps import _system_dependency
from builder.native.inspect import native_files
from builder.toolchain import resolve_toolchain


def _target_installation() -> dict:
    """只在所选解释器下查询安装信息，宿主仍独立运行 pytest 和构建 CLI。"""
    executable = os.environ.get("BUILDER_E2E_PYTHON", sys.executable)
    probe = """
import json, sys, sysconfig
from importlib.util import find_spec
keys = ('PYTHONFRAMEWORK', 'PYTHONFRAMEWORKVERSION', 'PYTHONFRAMEWORKPREFIX',
        'LIBDIR', 'LDLIBRARY', 'INSTSONAME', 'EXT_SUFFIX')
pip = find_spec('pip')
print(json.dumps(dict(version=sys.version_info[:3], implementation=sys.implementation.name,
                      executable=sys._base_executable, base_prefix=sys.base_prefix,
                      stdlib=sysconfig.get_path('stdlib'), include=sysconfig.get_path('include'),
                      pip=pip.origin if pip else None, **{k: sysconfig.get_config_var(k) for k in keys})))
"""
    info = json.loads(subprocess.check_output([executable, "-I", "-c", probe], timeout=15))
    if info["implementation"] != "cpython" or info["version"][:2] < [3, 11]:
        raise RuntimeError(f"Set BUILDER_E2E_PYTHON to a native CPython 3.11+ interpreter, got {executable}")
    if not info["pip"]:
        raise RuntimeError(f"E2E target Python has no pip: {executable}")
    return info


def test_e2e_python_is_independent_of_build_host(monkeypatch):
    """目标探针与构建命令必须分别使用指定目标和测试宿主。"""
    executable = "other python"
    monkeypatch.setenv("BUILDER_E2E_PYTHON", executable)
    info = dict(implementation="cpython", version=[3, 11, 7], pip="pip/__init__.py")

    def probe(command, **kwargs):
        assert command[0] == executable
        return json.dumps(info)

    monkeypatch.setattr(subprocess, "check_output", probe)
    assert _target_installation() == info
    monkeypatch.setattr(subprocess, "run", lambda command, **kwargs: (command, kwargs["env"]))
    command, env = _run_build(Path("repo"), "--lock")
    assert command[0] == env["BUILDER_PYTHON"] == sys.executable
    info["version"] = [3, 10, 10]
    with pytest.raises(RuntimeError, match="BUILDER_E2E_PYTHON"):
        _target_installation()


def _target_libpython(info: dict) -> Path:
    """优先使用搬迁后的目标安装路径，兼容 macOS framework 和共享库布局。"""
    candidates = []
    libdir = info["LIBDIR"]
    framework = info.get("PYTHONFRAMEWORK")
    if framework:
        version = info["PYTHONFRAMEWORKVERSION"] or ".".join(map(str, info["version"][:2]))
        prefix = info["PYTHONFRAMEWORKPREFIX"]
        candidates.append(Path(info["stdlib"]).parent.parent / framework)
        if prefix:
            candidates.append(Path(prefix) / f"{framework}.framework" / "Versions" / version / framework)
        if libdir:
            candidates.append(Path(libdir).parent / framework)
    roots = [Path(info["base_prefix"]) / "lib"]
    if libdir:
        roots.append(Path(libdir))
    for root in roots:
        for name in (info["LDLIBRARY"], info["INSTSONAME"]):
            if name and "/" not in name and not name.endswith(".a"):
                candidates.append(root / name)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise RuntimeError("Target libpython not found; tried: " + ", ".join(map(str, candidates)))


def test_target_libpython_uses_relocated_base_prefix(tmp_path):
    """验证搬迁后的解释器基目录优先于构建时遗留路径。"""
    library = tmp_path / "lib" / "libpython3.13.so.1.0"
    library.parent.mkdir()
    library.write_bytes(b"fixture")
    old = tmp_path / "old-install" / "lib"
    old.mkdir(parents=True)
    (old / library.name).write_bytes(b"other installation")
    values = {
        "base_prefix": str(tmp_path),
        "LIBDIR": str(old),
        "LDLIBRARY": "libpython3.13.so",
        "INSTSONAME": library.name,
    }
    assert _target_libpython(values) == library


def _complete_linux_runtime(runtime: Path, target, base_prefix: Path) -> None:
    """补齐 Linux 测试运行时的传递动态库并写入相对 RPATH。

    Copy the selected interpreter's non-system dependencies into the fixture.

    Unlike PBS, setup-python's interpreter depends on distribution libraries.
    ldd is used only on these trusted, native host inputs and includes their
    transitive dependencies. Production closure rules must not be weakened to
    compensate for an incomplete test runtime.
    """
    lib = runtime / "lib"
    dependencies: dict[str, Path] = {}
    # Standalone Python carries Tcl/Tk and other libraries beside libpython.
    # The copied extensions' relative RPATH no longer reaches that host tree.
    env = dict(os.environ)
    env["LD_LIBRARY_PATH"] = str(base_prefix / "lib") + (
        os.pathsep + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else ""
    )
    for binary in native_files(runtime, target):
        result = subprocess.run(["ldd", str(binary)], env=env, capture_output=True, text=True, check=True)
        for line in result.stdout.splitlines():
            if "=>" not in line:
                continue
            name, resolved = (part.strip() for part in line.split("=>", 1))
            if resolved == "not found":
                raise RuntimeError(f"E2E host runtime dependency missing: {binary}: {name}")
            if _system_dependency(name, target):
                continue
            source = Path(resolved.rsplit(" (", 1)[0])
            if not source.is_absolute() or not source.is_file():
                raise RuntimeError(f"Invalid ldd dependency: {binary}: {line}")
            previous = dependencies.get(name)
            if previous is not None and previous.resolve() != source.resolve():
                raise RuntimeError(f"Conflicting E2E host runtime dependency: {name}")
            dependencies[name] = source
    for name, source in dependencies.items():
        destination = lib / name
        if not destination.exists():
            shutil.copyfile(source, destination)
        elif destination.read_bytes() != source.read_bytes():
            raise RuntimeError(f"Conflicting E2E runtime library: {destination}")
    for binary in native_files(runtime, target):
        relative = Path(os.path.relpath(lib, binary.parent)).as_posix()
        rpath = "$ORIGIN" if relative == "." else "$ORIGIN/" + relative
        subprocess.run(["patchelf", "--set-rpath", rpath, str(binary)], check=True)


def _make_local_runtime(repo: Path, info: dict) -> TargetPython:
    """复制目标解释器与标准库，为测试 wheel 提供相同的目标 SDK。

    Build a local runtime + SDK fixture from the selected interpreter.

    The fixture mirrors the directory layout of a downloaded PBS runtime so the
    full build chain (runtime manifest, launcher, Cython extensions, packaging,
    target smoke) can be exercised without network access. Windows keeps the
    python.exe + Lib/ + DLLs/ layout; Unix keeps bin/ + lib/pythonX.Y.
    """
    target = host_target()
    version = ".".join(map(str, info["version"]))
    prefix = Path(info["base_prefix"])
    python = Path(info["executable"])
    runtime = repo / "runtimes" / target.key / version
    sdk = repo / "build" / "e2e-sdk" / target.key / version
    spec = RuntimeSpec("local", version, target, runtime, sdk, wheel_platforms(target))
    major_minor = spec.major_minor
    digits = major_minor.replace(".", "")
    for path in (runtime, sdk):
        if path.exists():
            shutil.rmtree(path)
    runtime.mkdir(parents=True)
    (sdk / "bin").mkdir(parents=True)
    (sdk / "include").mkdir(parents=True)

    stdlib = Path(info["stdlib"])
    ignore = shutil.ignore_patterns("site-packages", "__pycache__")

    if target.os == "windows":
        shutil.copyfile(python, runtime / "python.exe")
        dlls = [prefix / f"python{digits}.dll"]
        dlls += list(prefix.glob("vcruntime140*.dll"))
        for dll in dlls:
            shutil.copyfile(dll, runtime / dll.name)
        shutil.copytree(stdlib, runtime / "Lib", symlinks=True, ignore=ignore)
        extension_dir = prefix / "DLLs"
        if extension_dir.is_dir():
            shutil.copytree(extension_dir, runtime / "DLLs", symlinks=True, ignore=ignore)
        # The CPython import libraries (libs/python3XX.lib) are what
        # build_target_extensions links the target extensions against. They are
        # a compiler input, so they belong to the SDK tree and not to the
        # runtime that ships; a fixture without them stops at [2/6] with
        # "Import library of target Python ... not found under the SDK tree".
        shutil.copytree(prefix / "libs", sdk / "libs", symlinks=True, ignore=ignore)
        executable_name = "python.exe"
    else:
        (runtime / "bin").mkdir()
        (runtime / "lib").mkdir()
        executable = runtime / "bin" / f"python{major_minor}"
        if target.os == "macos":
            # A framework interpreter cannot be relocated by copying it: the
            # launcher stub resolves its libpython relative to its own path
            # (Xcode Command Line Tools uses @executable_path/../Python3) or
            # re-execs the app bundle next to the library it loaded, so the copy
            # dies in dyld before Python starts. Link to the selected interpreter
            # instead. The bundled libpython below is what the packaged launcher
            # loads, and PYTHONHOME still points the target smoke at the
            # fixture's own stdlib and staged packages.
            executable.symlink_to(python.resolve())
        else:
            shutil.copyfile(python, executable)
            executable.chmod(0o755)
        # The launcher looks for a PBS-shaped libpython (libpython3.X.dylib /
        # libpython3.X.so) in runtime/lib, so a framework build's bare
        # "Python" filename must be renamed on the way in.
        suffix = ".dylib" if target.os == "macos" else ".so"
        bundled_libpython = runtime / "lib" / f"libpython{major_minor}{suffix}"
        shutil.copyfile(_target_libpython(info), bundled_libpython)
        if target.os == "macos":
            # A downloaded PBS runtime ships a library whose signature survives
            # being moved. A framework build does not: its Developer ID
            # signature is bound to the framework's Info.plist, so dyld rejects
            # the copy ("code signature invalid") and the launcher cannot load
            # the runtime it was just handed.
            ad_hoc_sign(bundled_libpython)
        shutil.copytree(stdlib, runtime / "lib" / f"python{major_minor}", symlinks=target.os != "linux", ignore=ignore)
        if target.os == "linux":
            _complete_linux_runtime(runtime, target, prefix)
        executable_name = f"python{major_minor}"

    # 解析 marker 必须运行目标 Python；夹具自带 pip，保持离线且不借用宿主 site-packages。
    site = runtime / ("Lib/site-packages" if target.os == "windows" else f"lib/python{major_minor}/site-packages")
    shutil.copytree(Path(info["pip"]).parent, site / "pip", ignore=ignore)

    sdk_python = sdk / "bin" / executable_name
    include = sdk / "include" / f"python{major_minor}"
    if target.os == "windows":
        # Windows 依赖解析执行 SDK 的 python.exe，必须能独立加载对应 DLL、标准库和 pip。
        shutil.copytree(runtime, sdk_python.parent, dirs_exist_ok=True)
    else:
        shutil.copyfile(python, sdk_python)
    shutil.copytree(info["include"], include, symlinks=True, ignore=ignore)
    write_manifest(runtime, build_manifest(spec, {"python_executable": sdk_python, "include_dir": include}))
    return TargetPython(target, sdk, sdk_python, include, version, major_minor, spec.abi_tag, info["EXT_SUFFIX"])


def _compiler_environment(target) -> dict[str, str]:
    """构造测试原生模块编译所需环境，保留工具链路径。"""
    env = dict(os.environ)
    env.update(resolve_toolchain(target).env)
    return env


def _make_app_native_tree(repo: Path, target) -> None:
    """构建应用自带的原生依赖链，覆盖发布时的依赖收集。

    Application-owned native libraries that depend on each other."""
    native = repo / "app" / "src" / "config"
    native.mkdir(parents=True, exist_ok=True)
    env = _compiler_environment(target)
    if target.os == "windows":
        cc = shutil.which("cl", path=env.get("PATH"))
        if not cc:
            pytest.skip("cl.exe is required to build the app-native DLL fixture")
        child_c = native / "child.c"
        parent_c = native / "parent.c"
        child_c.write_text("__declspec(dllexport) int demo_child(void) { return 7; }\n", encoding="utf-8")
        parent_c.write_text(
            "__declspec(dllimport) int demo_child(void);\n__declspec(dllexport) int demo_parent(void) { return demo_child(); }\n",
            encoding="utf-8",
        )
        subprocess.run([cc, "/nologo", "/LD", "/O2", str(child_c), "/Fe:" + str(native / "demo_child.dll"), "/Fo:" + str(native / "child.obj")], check=True, cwd=repo, env=env)
        subprocess.run([cc, "/nologo", "/LD", "/O2", str(parent_c), "/Fe:" + str(native / "demo_parent.dll"), "/Fo:" + str(native / "parent.obj"), "/link", "/LIBPATH:" + str(native), "demo_child.lib"], check=True, cwd=repo, env=env)
        for leftover in native.glob("*.obj"):
            leftover.unlink()
        return

    cc = shutil.which("clang") or shutil.which("gcc") or shutil.which("cc")
    if not cc:
        pytest.skip("a host C compiler is required for the app-native fixture")
    child_c = native / "child.c"
    parent_c = native / "parent.c"
    child_c.write_text("int demo_child(void) { return 7; }\n", encoding="utf-8")
    parent_c.write_text("extern int demo_child(void); int demo_parent(void) { return demo_child(); }\n", encoding="utf-8")
    if target.os == "macos":
        child, parent = native / "libdemo_child.dylib", native / "libdemo_parent.dylib"
        subprocess.run([cc, "-dynamiclib", "-O2", str(child_c), "-install_name", "@rpath/libdemo_child.dylib", "-o", str(child)], check=True, cwd=repo)
        subprocess.run([cc, "-dynamiclib", "-O2", str(parent_c), "-L", str(native), "-ldemo_child", "-install_name", "@rpath/libdemo_parent.dylib", "-o", str(parent)], check=True, cwd=repo)
    else:
        child, parent = native / "libdemo_child.so", native / "libdemo_parent.so"
        subprocess.run([cc, "-shared", "-fPIC", "-O2", str(child_c), "-o", str(child)], check=True, cwd=repo)
        subprocess.run([cc, "-shared", "-fPIC", "-O2", str(parent_c), "-L", str(native), "-ldemo_child", "-Wl,-rpath,$ORIGIN", "-o", str(parent)], check=True, cwd=repo)
    child_c.unlink()
    parent_c.unlink()


def _make_test_wheels(repo: Path, python: TargetPython) -> Path:
    """生成纯 Python 和原生测试 wheel，供离线 E2E 构建使用。"""
    from test_wheels import make_native_wheel, make_wheel

    wheel_dir = repo / "build" / "e2e-wheelhouse"
    if wheel_dir.exists():
        shutil.rmtree(wheel_dir)
    wheel_dir.mkdir(parents=True, exist_ok=True)
    make_wheel(wheel_dir, requires_dist="demo-native==1.0.0")
    # The packaged application imports this wheel, so it has to be built for the
    # host architecture and tagged with the host platform: a wheel compiled for
    # another architecture would only surface at the very end of the build.
    make_native_wheel(wheel_dir, target_python=python)
    return wheel_dir


def _prepare_repo() -> Path:
    """创建隔离仓库副本并注入测试配置、本地运行时和离线依赖。"""
    info = _target_installation()
    source_repo = Path(__file__).parents[2]
    temp_root = Path(tempfile.mkdtemp(prefix="py-upper-e2e-"))
    repo = temp_root / "repo"
    shutil.copytree(
        source_repo,
        repo,
        ignore=shutil.ignore_patterns(".git", ".cache", ".tmp", "build", "dist", "runtimes", "__pycache__", ".pytest_cache"),
        symlinks=True,
    )
    python = _make_local_runtime(repo, info)
    version = python.python_version
    wheel_dir = _make_test_wheels(repo, python)

    pyproject = repo / "app" / "pyproject.toml"
    project = pyproject.read_text(encoding="utf-8")
    start = project.index("[tool.builder.runtime]")
    end = project.index("[tool.builder.dependencies]")
    project = project[:start] + (
        "[tool.builder.runtime]\n"
        'provider = "local"\n'
        f'python = "{version}"\n'
        'runtime = "runtimes/{target}/{python}"\n'
        'sdk = "build/e2e-sdk/{target}/{python}"\n\n'
    ) + project[end:]
    # Only the wheel source is injected: everything else in the section stays
    # as configured, because the fixture wheel must satisfy the same resolver
    # configuration the build reads. Rewriting the whole section used to drop
    # the manylinux baselines, so the fixture wheel kept the host's tag while
    # the build resolved the fallback baseline, and pip rejected the wheel.
    project, injected = re.subn(
        r"^\[tool\.builder\.dependencies\]\n",
        lambda match: match.group(0) + f'find_links = ["{wheel_dir.relative_to(repo).as_posix()}"]\nno_index = true\n',
        project,
        count=1,
        flags=re.M,
    )
    assert injected == 1, "app/pyproject.toml must declare [tool.builder.dependencies]"
    project, replaced = re.subn(
        # Anchor to the start of the line: a commented-out example of the key
        # must never win over the declaration that is actually in effect.
        r"^dependencies = \[[^\]]*\]",
        'dependencies = ["demo-pkg==1.0.0", "demo-native==1.0.0"]',
        project,
        count=1,
        flags=re.M,
    )
    assert replaced == 1, "could not rewrite [project].dependencies in the E2E fixture"
    pyproject.write_text(project, encoding="utf-8")

    main_py = repo / "app" / "src" / "main.py"
    main_py.write_text(
        "import demo_native\n"
        "import demo_pkg\n"
        "import sys\n\n\n"
        "def main() -> None:\n"
        "    from importlib.metadata import version\n"
        f'    assert sys.version_info[:3] == {tuple(info["version"])}\n'
        '    assert version("demo-pkg") == "1.0.0"\n'
        '    assert demo_pkg.VALUE == "ok"\n'
        "    assert demo_native.value() == 42\n"
        '    print("E2E APP OK")\n\n\n'
        'if __name__ == "__main__":\n'
        "    main()\n",
        encoding="utf-8",
    )
    return temp_root


def _work_root(repo):
    """定位隔离应用的工作树，避免夹具依赖旧的共享目标布局。"""
    from builder.config import BuildContext, use_context, work_dir
    with use_context(BuildContext(repo / "app", repo / "build")):
        return work_dir()


def _run_build(repo: Path, *args: str) -> subprocess.CompletedProcess:
    """在隔离仓库启动构建 CLI，捕获退出码和输出供断言诊断。"""
    env = dict(os.environ)
    env["BUILDER_PYTHON"] = sys.executable
    env["BUILDER_E2E"] = "1"
    env["BUILDER_BUILD_ROOT"] = str(repo / "build")
    # --run must not wait for a window server.
    env["BUILDER_HEADLESS"] = "1"
    return subprocess.run(
        [sys.executable, "tools/build.py", *args],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _packaged_root(repo: Path, target) -> Path:
    """按平台布局定位测试应用的正式产物根目录。

    The bundle directory, named after the configured application name.

    Read from the fixture's own ``app/pyproject.toml``: a hardcoded name would
    make a rename silently point this test at a directory that no longer
    exists.
    """
    with (repo / "app" / "pyproject.toml").open("rb") as handle:
        app_name = tomllib.load(handle)["tool"]["builder"]["app"]["name"]
    if target.os == "macos":
        return repo / "dist" / f"{app_name}.app" / "Contents" / "Resources"
    return repo / "dist" / app_name


def _assert_relocated_launcher(repo: Path, target, destination: Path) -> None:
    """搬迁产物后启动并检查行为与文件快照，验证独立部署能力。

    A cold user profile and foreign cwd must be enough to run a copied app."""
    resources = _packaged_root(repo, target)
    source = resources.parents[1] if target.os == "macos" else resources
    copied = destination / "迁移 安装" / source.name
    shutil.copytree(source, copied, symlinks=True)
    if target.os == "windows":
        with (repo / "app" / "pyproject.toml").open("rb") as handle:
            version = tomllib.load(handle)["tool"]["builder"]["runtime"]["python"]
        digits = "".join(version.split(".")[:2])
        # Match python.org's isolation sidecar on this Lib/DLLs fixture. The
        # embedded PyConfig must win without renaming or deleting the file.
        (copied / "runtime" / f"python{digits}._pth").write_text("Lib\nDLLs\n.\n", encoding="utf-8")
    binary_dir = copied / "Contents" / "MacOS" if target.os == "macos" else copied
    old_name = (source.stem if target.os == "macos" else source.name)
    old_name += ".exe" if target.os == "windows" else ""
    executable = binary_dir / ("Renamed.exe" if target.os == "windows" else "Renamed")
    (binary_dir / old_name).rename(executable)
    profile = destination / "新用户"
    cwd = destination / "unrelated-cwd"
    profile.mkdir(parents=True)
    cwd.mkdir()

    # Keep OS service variables on Windows, but no development PATH, Python,
    # Qt or dynamic-loader overrides that can hide missing bundle inputs.
    os_keys = {"systemroot", "windir", "comspec", "pathext", "temp", "tmp"}
    env = {key: value for key, value in os.environ.items() if key.lower() in os_keys}
    env.update({
        "PATH": str(binary_dir), "HOME": str(profile), "USERPROFILE": str(profile),
        "LOCALAPPDATA": str(profile / "AppData"), "XDG_CACHE_HOME": str(profile / ".cache"),
        "BUILDER_EGG_CACHE": str(profile / "中文 缓存"),
        "BUILDER_NO_DIALOG": "1", "BUILDER_HEADLESS": "1",
    })
    # An isolated embedded interpreter must select its own UTF-8 codec. A
    # desktop locale or PYTHONUTF8 override must not make Unicode installs work.
    env.update(LC_ALL="C", PYTHONUTF8="0")

    def snapshot():
        """记录产物文件摘要及符号链接目标，用于发现启动时污染。"""
        return {
            path.relative_to(copied).as_posix(): (
                os.readlink(path) if path.is_symlink() else hashlib.sha256(path.read_bytes()).hexdigest()
            )
            for path in copied.rglob("*") if path.is_file() or path.is_symlink()
        }

    before = snapshot()
    modes = {}
    if os.name != "nt":
        for path in [copied, *copied.rglob("*")]:
            if path.is_symlink():
                continue
            modes[path] = path.stat().st_mode
            path.chmod(modes[path] & ~0o222)
    hidden = repo.with_name(repo.name + "-hidden")
    repo.rename(hidden)
    try:
        # POSIX subprocess searches env['PATH']; Windows CreateProcess uses
        # the parent's search path, so provide the image and still vary argv0.
        options = {"executable": str(executable)} if os.name == "nt" else {}
        for smoke in (False, True):
            if smoke:
                env["BUILDER_SMOKE"] = "1"
            result = subprocess.run(
                [executable.name], cwd=cwd, env=env, capture_output=True,
                text=True, encoding="utf-8", timeout=60, **options,
            )
            assert result.returncode == 0, result.stdout + result.stderr
            assert ("SMOKE PASS launcher" if smoke else "E2E APP OK") in result.stdout
        assert snapshot() == before, "launching must not modify the installed bundle"
    finally:
        hidden.rename(repo)
        for path, mode in modes.items():
            path.chmod(mode)


@pytest.mark.skipif(os.environ.get("BUILDER_E2E") != "1", reason="set BUILDER_E2E=1 to run the full local build E2E")
def test_local_build_end_to_end_with_third_party_dependency():
    """执行包含第三方依赖的完整构建、锁定复建和搬迁运行。"""
    target = host_target()
    temp_root = _prepare_repo()
    try:
        repo = temp_root / "repo"
        result = _run_build(repo, "--run", "--target", target.key)
        assert result.returncode == 0, result.stdout + "\n" + result.stderr
        assert "SMOKE PASS launcher" in result.stdout
        assert "E2E APP OK" in result.stdout
        # The Qt window is gated by the integration run, which builds the real
        # dependency set; this fixture application has no PySide6.

        packaged = _packaged_root(repo, target) / "site-packages"
        assert (packaged / "demo_pkg" / "__init__.py").exists()
        extension = ".pyd" if target.os == "windows" else ".so"
        assert any(path.name.startswith("demo_native") and path.suffix == extension for path in packaged.iterdir())
        assert not (packaged / "main.py").exists()

        wheel_manifest = json.loads((_work_root(repo) / "wheels" / target.key / "manifest.json").read_text(encoding="utf-8"))
        assert sorted(wheel_manifest["requirements"]) == ["demo-native==1.0.0", "demo-pkg==1.0.0"]
        wheel_names = {item["file"] for item in wheel_manifest["wheels"]}
        assert any(name.startswith("demo_pkg-") for name in wheel_names)
        assert any(name.startswith("demo_native-") for name in wheel_names)
        assert sorted(wheel_manifest["imports"]) == ["demo_native", "demo_pkg"]

        # lock / --locked round trip: the lock file must be the authority for
        # runtime, SDK and wheel inputs without re-resolving anything.
        lock = _run_build(repo, "--lock", "--target", target.key)
        assert lock.returncode == 0, lock.stdout + "\n" + lock.stderr
        assert (repo / "app" / "builder.lock.json").exists()
        shutil.rmtree(_work_root(repo) / "wheels")
        locked = _run_build(repo, "--locked", "--target", target.key)
        assert locked.returncode == 0, locked.stdout + "\n" + locked.stderr
        _assert_relocated_launcher(repo, target, temp_root / "deployment")
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


@pytest.mark.skipif(os.environ.get("BUILDER_E2E") != "1", reason="set BUILDER_E2E=1 to run the full local build E2E")
def test_local_build_embeds_application_owned_native_libraries():
    """执行含应用自有原生依赖的完整构建，验证搬迁后仍能加载。

    Application-owned libraries must resolve their own dependency closure."""
    target = host_target()
    temp_root = _prepare_repo()
    try:
        repo = temp_root / "repo"
        _make_app_native_tree(repo, target)
        result = _run_build(repo, "--run", "--target", target.key)
        assert result.returncode == 0, result.stdout + "\n" + result.stderr
        assert "E2E APP OK" in result.stdout

        site = _packaged_root(repo, target) / "site-packages"
        bundled = sorted(path.name for path in (site / "config").iterdir())
        # The fixture builds one shared library per host, so the bundled names
        # follow the host's convention rather than a single hard-coded one.
        if target.os == "windows":
            expected = ("demo_parent.dll", "demo_child.dll")
        elif target.os == "macos":
            expected = ("libdemo_parent.dylib", "libdemo_child.dylib")
        else:
            expected = ("libdemo_parent.so", "libdemo_child.so")
        assert all(name in bundled for name in expected), bundled

        report = json.loads((_work_root(repo) / "native-deps" / target.key / "report.json").read_text(encoding="utf-8"))
        assert report, "native dependency report must not be empty"
        assert not [item for item in report if item["unresolved"]], report
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
