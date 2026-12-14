#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :config.py
@时间    :2026/09/30 14:12:55
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :把应用 TOML 转为目标平台、ABI、路径和有效构建选项。路径以选定应用根为准。
'''

from __future__ import annotations

import os
import hashlib
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from pathlib import Path

from .appdir import selected_app_dir

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[2]


CACHE = ROOT / ".cache"


def build_root() -> Path:
    """解析唯一构建根；相对覆盖路径以仓库为基准。"""
    value = os.environ.get("BUILDER_BUILD_ROOT")
    path = Path(value) if value else Path(os.environ.get("TMPDIR") or "/tmp") / "py_upper-build"
    return path if path.is_absolute() else ROOT / path


def validate_build_root(path: Path) -> Path:
    """拒绝系统根、用户目录、仓库祖先和发布树，包含符号链接别名。"""
    resolved = path.resolve()
    protected = (ROOT.resolve(), Path.home().resolve(), (ROOT / "dist").resolve())
    system_roots = {Path(p).resolve() for p in ("/tmp", "/usr", "/etc", "/var", "/opt", "/bin", "/lib")}
    system_roots.add(Path(os.environ.get("TMPDIR") or "/tmp").resolve())
    applications = (app_dir().resolve(), (ROOT / "app").resolve())
    inputs = [(ROOT / name).resolve() for name in ("tools", "launcher", "tests", "docs", ".git", ".github")]
    for application in applications:
        inputs.extend((application / name).resolve() for name in ("src", "resources"))
    if (any(resolved == app or resolved in app.parents for app in applications)
            or any(resolved == item or item in resolved.parents for item in inputs)
            or resolved == Path(resolved.anchor) or resolved in system_roots or
            any(resolved == item or resolved in item.parents for item in protected) or
            protected[2] in resolved.parents):
        raise RuntimeError(f"Unsafe build root: {path}")
    return resolved


DIST = ROOT / "dist"
RUNTIMES = ROOT / "runtimes"
LAUNCHER = ROOT / "launcher"
# The application configuration. The bundled example keeps a tracked template
# and a Git-ignored working copy; an application supplied with --app or
# BUILDER_APP_DIR normally has only pyproject.toml.
@dataclass(frozen=True)
class BuildContext:
    """一次构建选择的应用、工作目录和锁模式；不在导入时读取环境。"""
    app: Path
    build: Path
    locked: bool = False
    _config_snapshot: tuple[dict, bytes] | None = field(default=None, init=False, repr=False, compare=False)

    @classmethod
    def create(cls, app=None, *, locked=False):
        """CLI 解析完成后选择路径，显式应用参数优先于环境。"""
        from .appdir import resolve_app_dir
        return cls(resolve_app_dir(str(app)) if app else selected_app_dir(ROOT / "app"),
                   build_root(), locked)

    @property
    def _snapshot(self):
        """首次使用时读取配置快照，后续阶段共享同一份输入。"""
        if self._config_snapshot is None:
            snapshot = _read_app_config(self.app / "pyproject.toml", self.app / "pyproject.toml.example")
            object.__setattr__(self, "_config_snapshot", snapshot)
        return self._config_snapshot


_context = ContextVar("builder_context", default=None)


def current_context() -> BuildContext:
    """构建阶段必须位于显式作用域内，遗漏上下文直接失败。"""
    context = _context.get()
    if context is None:
        raise RuntimeError("No active BuildContext; use use_context(BuildContext.create(...))")
    return context


@contextmanager
def use_context(context):
    """绑定一次同步构建的上下文，异常退出和嵌套调用都恢复上一作用域。"""
    token = _context.set(context)
    try:
        yield context
    finally:
        _context.reset(token)


def app_dir():
    """返回本次应用根。"""
    return current_context().app


def build_dir():
    """返回本次构建根。"""
    return current_context().build


def app_config_path():
    """应用配置路径始终由应用根派生。"""
    return app_dir() / "pyproject.toml"


def app_template_path():
    """模板路径始终由应用根派生。"""
    return app_dir() / "pyproject.toml.example"


def lock_path():
    """输入锁属于应用，多个外部应用不再覆盖同一个仓库锁。"""
    return app_dir() / "builder.lock.json"


@dataclass(frozen=True)
class Target:
    os: str
    arch: str
    triple: str

    @property
    def key(self) -> str:
        """返回操作系统和架构组成的稳定目标标识，用作缓存与输出目录名。"""
        return f"{self.os}-{self.arch}"

    def wheel_platforms(self, baselines: tuple[str, ...]) -> tuple[str, ...]:
        """按显式基线返回目标 wheel 平台标签，不读取构建上下文。"""
        if self.os == "windows":
            return {
                "x86": ("win32",),
                "x86_64": ("win_amd64",),
                "arm64": ("win_arm64",),
            }[self.arch]
        if self.os == "macos":
            if self.arch == "arm64":
                return (
                    "macosx_13_0_arm64",
                    "macosx_12_0_arm64",
                    "macosx_11_0_arm64",
                    "macosx_13_0_universal2",
                    "macosx_12_0_universal2",
                    "macosx_11_0_universal2",
                )
            return (
                "macosx_13_0_x86_64",
                "macosx_12_0_x86_64",
                "macosx_11_0_x86_64",
                "macosx_10_15_x86_64",
                "macosx_13_0_universal2",
                "macosx_12_0_universal2",
                "macosx_11_0_universal2",
            )
        if self.os == "linux":
            arch = {"x86_64": "x86_64", "arm64": "aarch64"}[self.arch]
            return tuple(_manylinux_tag(baseline, arch) for baseline in baselines)
        raise RuntimeError(f"Unsupported target: {self.key}")

    @property
    def extension_platform(self) -> str:
        """返回目标原生扩展文件名的平台片段，与构建宿主无关。"""
        if self.os == "windows":
            return {"x86": "win32", "x86_64": "win_amd64", "arm64": "win_arm64"}[self.arch]
        if self.os == "linux":
            return "x86_64-linux-gnu" if self.arch == "x86_64" else "aarch64-linux-gnu"
        return "darwin"


@dataclass(frozen=True)
class RuntimeSpec:
    provider: str
    python: str
    target: Target
    root: Path
    sdk_root: Path
    platform_tags: tuple[str, ...]

    @property
    def major_minor(self) -> str:
        """从固定运行时版本提取主次版本。"""
        return ".".join(self.python.split(".")[:2])

    @property
    def abi_tag(self) -> str:
        """由主次版本生成目标 CPython ABI 标签。"""
        return f"cp{self.major_minor.replace('.', '')}"


@dataclass(frozen=True)
class TargetPython:
    """The target interpreter as a *build input*, not as a release runtime.

    ``sdk_root`` is the full SDK tree the compiler is pointed at: headers and
    the import library both live there. The runtime that ships in ``dist/`` is
    a different tree and holds no build input at all — on Windows it is the
    python.org embeddable layout, which has no ``libs/`` directory.

    ``executable`` is the interpreter used to run the target-arch smoke test,
    and ``include_dir`` the directory holding ``Python.h``.
    """

    target: Target
    sdk_root: Path
    executable: Path
    include_dir: Path
    python_version: str
    python_major_minor: str
    abi_tag: str
    extension_suffix: str


TARGETS = {
    "windows-x86": Target("windows", "x86", "i686-pc-windows-msvc"),
    "windows-x86_64": Target("windows", "x86_64", "x86_64-pc-windows-msvc"),
    "windows-arm64": Target("windows", "arm64", "aarch64-pc-windows-msvc"),
    "macos-x86_64": Target("macos", "x86_64", "x86_64-apple-darwin"),
    "macos-arm64": Target("macos", "arm64", "aarch64-apple-darwin"),
    "linux-x86_64": Target("linux", "x86_64", "x86_64-unknown-linux-gnu"),
    "linux-arm64": Target("linux", "arm64", "aarch64-unknown-linux-gnu"),
}


def manylinux_baselines() -> list[str]:
    """读取并校验 manylinux 基线列表；保留配置顺序供 pip 选择目标 wheel。

    Configured manylinux baselines, newest first.

    A single baseline is not enough for modern projects: PySide6 publishes
    ``manylinux_2_34_x86_64`` and ``manylinux_2_39_aarch64`` wheels, so the
    per-arch requirement differs. Listing several baselines lets pip pick the
    best match for each target while keeping the older ones as fallback.
    """
    value = dependency_config().get("manylinux")
    if value in (None, ""):
        return ["manylinux_2_17"]
    if isinstance(value, str):
        baselines = [value]
    elif isinstance(value, list):
        baselines = [str(item) for item in value]
    else:
        raise RuntimeError(
            "[tool.builder.dependencies].manylinux must be a manylinux_X_Y string or an array of them"
        )
    cleaned = [baseline.strip() for baseline in baselines if str(baseline).strip()]
    if not cleaned:
        raise RuntimeError("[tool.builder.dependencies].manylinux must not be empty")
    for baseline in cleaned:
        if baseline != "manylinux2014" and not baseline.startswith("manylinux_"):
            raise RuntimeError("[tool.builder.dependencies].manylinux must be manylinux_X_Y or manylinux2014")
    return cleaned


def _manylinux_tag(baseline: str, arch: str) -> str:
    """把 ABI 基线和 Linux 架构拼成 wheel 平台标签。"""
    return f"manylinux2014_{arch}" if baseline == "manylinux2014" else f"{baseline}_{arch}"


def _readable_path(path: Path) -> str:
    """生成相对仓库的诊断路径；Windows 跨盘无法相对化时保留绝对路径。

    A path for error messages: project-relative when that is expressible.

    ``os.path.relpath`` raises ``ValueError`` when the two paths live on
    different Windows drives, which happens whenever the configuration is read
    from a temporary directory. A missing-configuration error must not turn into
    a path-arithmetic crash, so fall back to the absolute path.
    """
    try:
        return os.path.relpath(path, ROOT)
    except ValueError:
        return str(path)


def app_config_label() -> str:
    """返回当前应用配置的可读诊断路径。

    The active application configuration path for diagnostics."""
    return _readable_path(app_config_path())


# TOML 类型在输入边界统一检查，后续访问器不负责容忍或修复非法数据。
_CONFIG_FIELDS = {
    "app": {"name": str, "identifier": str},
    "runtime": {"provider": str, "python": str, "runtime": str, "sdk": str},
    "pbs": {"release": str},
    "cython": {"include": list, "exclude": list, "merge": str},
    "build": {"jobs": int, "incremental": bool},
    "native": {"exclude": list},
    "dependencies": {"manylinux": (str, list), "find_links": list, "index_url": str,
                     "extra_index_urls": list, "no_index": bool, "timeout": int, "retries": int},
    "egg": {"enabled": bool, "key_hex": str, "backend": str, "compression": str},
    "optimize": {"profile": str, "qt": (str, list), "qt_software_opengl": bool,
                 "qt_locales": (str, list), "qt_image_formats": (str, list), "qt_platforms": (str, list),
                 "remove_python_caches": bool, "remove_runtime_pip": bool,
                 "remove_tests": bool, "remove_docs": bool, "strip_native": bool},
    "trim": {"preset": str, "site_packages": list, "site_packages_keep": list,
             "runtime": list, "runtime_keep": list},
    "windows": {"architectures": list}, "macos": {"architectures": list}, "linux": {"architectures": list},
}


def _validate_fields(table, fields, label):
    """拒绝未知字段、隐式转换及非字符串数组成员。"""
    if not isinstance(table, dict):
        raise RuntimeError(f"[{label}] must be a table")
    for key, value in table.items():
        if key not in fields:
            raise RuntimeError(f"Unknown configuration field: [{label}].{key}")
        expected = fields[key]
        types = expected if isinstance(expected, tuple) else (expected,)
        if type(value) not in types:
            raise RuntimeError(f"[{label}.{key}] must be a table" if expected is dict else f"[{label}].{key} has invalid type; expected " + "/".join(t.__name__ for t in types))
        if isinstance(value, list) and any(not isinstance(item, str) or not item.strip() for item in value):
            raise RuntimeError(f"[{label}].{key} must contain nonempty strings")


def validate_configuration(data):
    """在首次配置快照建立时校验构建器拥有的全部字段。"""
    tool = data.get("tool", {})
    builder = tool.get("builder") if isinstance(tool, dict) else None
    if not isinstance(builder, dict):
        raise RuntimeError("[tool.builder] must be a table")
    _validate_fields(builder, {"entry": str, **dict.fromkeys(_CONFIG_FIELDS, dict)}, "tool.builder")
    for section, fields in _CONFIG_FIELDS.items():
        _validate_fields(builder.get(section, {}), fields, "tool.builder." + section)
    project = data.get("project", {})
    if not isinstance(project, dict):
        raise RuntimeError("[project] must be a table")
    _validate_fields({k: v for k, v in project.items() if k in {"name", "version", "dependencies"}},
                     {"name": str, "version": str, "dependencies": list}, "project")
    for section, fields in builder.items():
        if not isinstance(fields, dict):
            continue
        for key, value in fields.items():
            if isinstance(value, str) and not value.strip() and (section, key) != ("pbs", "release"):
                raise RuntimeError(f"[tool.builder.{section}].{key} must not be empty")
            if type(value) is int and value < 0:
                raise RuntimeError(f"[tool.builder.{section}].{key} must not be negative")
    return data


def _read_app_config(config_path, template_path) -> tuple[dict, bytes]:
    """读取当前应用 TOML；缺失时给出模板复制或应用选择提示。"""
    if not config_path.is_file():
        target = _readable_path(config_path)
        if template_path.is_file():
            example = _readable_path(template_path)
            raise RuntimeError(
                f"{target} is missing.\n"
                "Create your local configuration from the tracked template:\n"
                f"    cp {example} {target}"
            )
        example = _readable_path(template_path)
        raise RuntimeError(
            f"{target} is missing.\n"
            f"Create it from {example} when that template exists, or point "
            "--app (BUILDER_APP_DIR) at a directory containing pyproject.toml "
            "and src/."
        )
    raw = config_path.read_bytes()
    data = tomllib.loads(raw.decode("utf-8"))
    return validate_configuration(data), raw


def load_app_config() -> dict:
    """构建作用域使用一次配置快照，调用者取得独立值避免修改输入。"""
    return deepcopy(current_context()._snapshot[0])


def config_bytes() -> bytes:
    """构建来源摘要使用与语义配置相同的原始字节快照。"""
    return current_context()._snapshot[1]


def builder_config() -> dict:
    """读取唯一的 tool.builder 配置表；缺失或类型错误时明确失败。"""
    tool = load_app_config().get("tool")
    value = tool.get("builder") if isinstance(tool, dict) else None
    if not isinstance(value, dict):
        raise RuntimeError("[tool.builder] must be a table")
    return value


def project_config() -> dict:
    """读取项目元信息表；不存在时返回空字典。"""
    value = load_app_config().get("project", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


def project_version() -> str:
    """读取必填项目版本；空值抛出 RuntimeError。"""
    value = str(project_config().get("version") or "").strip()
    if not value:
        raise RuntimeError("[project].version is required")
    return value


def app_config() -> dict:
    """读取应用名称及标识配置子表。"""
    value = builder_config().get("app", {})
    if not isinstance(value, dict):
        raise RuntimeError("[tool.builder.app] must be a table")
    return value


def app_name() -> str:
    """返回应用显示和输出名称；拒绝空值、目录分隔符及点目录。"""
    value = app_config().get("name", "Upper")
    if (not isinstance(value, str) or not value.strip() or value.strip() in {".", ".."}
            or any(sep in value for sep in ("/", "\\"))):
        raise RuntimeError("[tool.builder.app].name must be a single application name")
    return value.strip()


def app_identifier() -> str:
    """返回应用缓存与平台标识；显式空值报错。"""
    value = app_config().get("identifier", "com.example.pyupper")
    if not isinstance(value, str):
        raise RuntimeError("[tool.builder.app].identifier must be a string")
    value = value.strip()
    if not value:
        raise RuntimeError("[tool.builder.app].identifier must not be empty")
    return value


def entry_path() -> Path:
    """解析 src 内的 Python 入口；拒绝越界路径、错误后缀和缺失文件。"""
    value = str(builder_config().get("entry") or "main.py").strip()
    root = (app_dir() / "src").resolve()
    path = (root / value).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise RuntimeError("[tool.builder].entry must stay under the application src/ directory") from exc
    if path.suffix != ".py" or not path.exists():
        raise RuntimeError(f"Application entry file does not exist: {path}")
    return path


def entry_module() -> str:
    """把已校验入口转换为可导入的点分模块名。"""
    return ".".join(entry_path().relative_to(app_dir() / "src").with_suffix("").parts)


def entry_source() -> str:
    """生成 launcher 调用 main 的入口源码；构建和校验共享此唯一来源。

    The program the launcher runs, generated from the configured entry module.

    It is not authored anywhere: the packaged entry only hands control to
    ``entry_module()``, and a hand-written copy would be a second place that
    names it. The packaging step compiles this text into the launcher, and
    ``--verify`` reads it back out of the launcher binary, so the two sides
    cannot drift.
    """
    return f'from {entry_module()} import main\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n'


def user_agent() -> str:
    """返回含项目版本的公开下载请求标识。"""
    return f"builder/{project_version()}"


def host_target() -> Target:
    """规范化当前系统和 CPU 名称；不支持的宿主抛出 RuntimeError。"""
    system = platform.system()
    machine = platform.machine().lower()
    aliases = {
        ("Windows", "amd64"): "windows-x86_64",
        ("Windows", "x86_64"): "windows-x86_64",
        ("Windows", "arm64"): "windows-arm64",
        ("Windows", "aarch64"): "windows-arm64",
        ("Windows", "x86"): "windows-x86",
        ("Darwin", "arm64"): "macos-arm64",
        ("Darwin", "aarch64"): "macos-arm64",
        ("Darwin", "x86_64"): "macos-x86_64",
        ("Darwin", "amd64"): "macos-x86_64",
        ("Linux", "arm64"): "linux-arm64",
        ("Linux", "aarch64"): "linux-arm64",
        ("Linux", "x86_64"): "linux-x86_64",
        ("Linux", "amd64"): "linux-x86_64",
    }
    name = aliases.get((system, machine))
    if not name:
        raise RuntimeError(f"Unsupported host: {system} {machine}")
    return TARGETS[name]


def validate_target(name: str | None) -> Target:
    """解析显式目标或采用宿主；未知名称以 SystemExit 报错。"""
    if not name:
        return host_target()
    target = TARGETS.get(name)
    if target is None:
        raise SystemExit(f"Unknown target: {name}; available: {', '.join(TARGETS)}")
    return target


def runtime_config() -> dict:
    """读取目标运行时配置表。"""
    value = builder_config().get("runtime", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


def python_version() -> str:
    """返回精确的 X.Y.Z 目标版本；不接受缺少补丁号的版本。"""
    value = str(runtime_config().get("python") or "").strip()
    parts = value.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        raise RuntimeError("[tool.builder.runtime].python must be an exact X.Y.Z Python version")
    if tuple(map(int, parts[:2])) < (3, 11):
        raise RuntimeError("Target Python 3.11 or newer is required")
    return value


def runtime_provider() -> str:
    """读取并校验 pbs 或 local 运行时提供方。"""
    provider = str(runtime_config().get("provider") or "pbs").strip().lower()
    if provider not in {"pbs", "local"}:
        raise RuntimeError(f"Unsupported runtime provider: {provider!r}; use 'pbs' or 'local'")
    return provider


def wheel_platforms(target: Target) -> tuple[str, ...]:
    """在配置边界选择 manylinux 基线，目标对象只计算显式输入。"""
    baselines = tuple(manylinux_baselines()) if target.os == "linux" else ()
    return target.wheel_platforms(baselines)


def runtime_spec(target: Target) -> RuntimeSpec:
    """汇总目标版本、提供方和 runtime/SDK 路径，不执行下载。"""
    provider = runtime_provider()
    python = python_version()
    if provider == "local":
        root = local_runtime_path(target)
        sdk = local_sdk_path(target)
    else:
        root = RUNTIMES / target.key / python
        sdk = CACHE / "pbs-sdk" / target.key / python
    return RuntimeSpec(provider, python, target, root, sdk, wheel_platforms(target))


def local_runtime_path(target: Target) -> Path:
    """解析 local 提供方的必填 runtime 路径。"""
    value = runtime_config().get("runtime")
    if not value:
        raise RuntimeError("[tool.builder.runtime].runtime is required when provider = 'local'")
    return _expand_target_path(str(value), target)


def local_sdk_path(target: Target) -> Path:
    """解析 local 提供方的必填 SDK 路径。"""
    value = runtime_config().get("sdk")
    if not value:
        raise RuntimeError("[tool.builder.runtime].sdk is required when provider = 'local'")
    return _expand_target_path(str(value), target)


def _expand_target_path(value: str, target: Target) -> Path:
    """展开目标占位符并相对框架根目录解析路径。"""
    return (ROOT / value.format(target=target.key, os=target.os, arch=target.arch, python=python_version())).resolve()


def pbs_release() -> str:
    """读取固定 PBS release；空字符串表示自动解析。"""
    cfg = builder_config().get("pbs", {})
    return str(cfg.get("release") or "").strip() if isinstance(cfg, dict) else ""


def cython_config() -> dict:
    """读取 Cython 源码选择和模块合并配置。"""
    value = builder_config().get("cython", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


MERGE_MODES = ("none", "directory", "all")

# Merged extension bundles live under this directory. The build packs them into
# the egg as stored entries and the launcher extracts and registers them before
# Py_Initialize; the Python egg loader never extracts this prefix.
BUNDLE_DIR = "builder_bundles"


def cython_merge_mode() -> str:
    """规范化模块合并粒度；未知值阻止构建。

    How application modules are packaged as native extensions.

    ``none`` keeps one extension per module. ``directory`` links leaf modules by
    top-level package so localized changes only rebuild that bundle.
    ``all`` links all leaves into one image to minimize native loads at startup.
    """
    value = cython_config().get("merge", "none")
    if value in MERGE_MODES:
        return value
    raise RuntimeError(
        "[tool.builder.cython].merge must be one of: " + ", ".join(MERGE_MODES)
    )


def optimize_config() -> dict:
    """读取 runtime 和第三方依赖的裁剪选项。"""
    value = builder_config().get("optimize", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


def trim_config() -> dict:
    """读取声明式删除及保留规则。

    ``[tool.builder.trim]``: declarative payload removal patterns."""
    value = builder_config().get("trim", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


def trim_policy(preset=None):
    """在触碰产物前验证裁剪规则，并叠加本次 CLI 预设。

    The configured trim policy, validated before a build touches a tree.

    ``preset`` lets ``--trim-preset`` select a named rule bundle for one build
    without editing the project configuration.
    """
    from .trim import TrimPolicy

    return TrimPolicy.from_config(trim_config(), preset)


def native_config() -> dict:
    """读取原生库排除与部署配置。"""
    value = builder_config().get("native", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


def native_exclude_patterns() -> list[str]:
    """返回非空原生库排除模式；不接受非数组配置。

    Glob patterns (relative to the bundled site-packages) to drop.

    Third-party wheels occasionally ship native files whose dependencies cannot
    exist in the bundle: PySide6's macOS wheel links the ODBC/Mimer/PostgreSQL
    Qt SQL drivers against build-machine absolute paths and references a
    QtQuickShapesDesignHelpers framework it does not ship. Those plugins are
    optional, so they are removed explicitly instead of failing the closure.
    """
    value = native_config().get("exclude", [])
    if value in (None, ""):
        return []
    if not isinstance(value, list):
        raise RuntimeError("[tool.builder.native].exclude must be an array of glob patterns")
    return [str(item).strip() for item in value if str(item).strip()]


def dependency_specs() -> list[str]:
    """读取项目直接依赖并去除空项；非数组配置抛出 RuntimeError。"""
    value = load_app_config().get("project", {}).get("dependencies", [])
    if not isinstance(value, list):
        raise RuntimeError("[project].dependencies must be an array of requirement strings")
    return [str(item).strip() for item in value if str(item).strip()]


def dependency_config() -> dict:
    """读取 wheel 解析、manylinux 及下载选项。"""
    value = builder_config().get("dependencies", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


def _positive_int(value, fallback: int, name: str) -> int:
    """读取非负整数配置；空值取默认，负数或无法转换时报错。"""
    if value is None or value == "":
        return fallback
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if parsed < 0:
        raise RuntimeError(f"{name} must not be negative")
    return parsed


def pip_transfer_args() -> list[str]:
    """只传递操作者显式设置的 pip 传输参数，不覆盖 pip 自身默认值。"""
    cfg = dependency_config()
    args = []
    for key in ("timeout", "retries"):
        value = cfg.get(key)
        if value in (None, ""):
            value = os.environ.get("BUILDER_PIP_" + key.upper())
        if value not in (None, ""):
            parsed = _positive_int(value, None, "[tool.builder.dependencies]." + key)
            args.extend(["--" + key, str(parsed)])
    return args


def pip_cache_dir() -> Path:
    """返回框架共享 pip 缓存目录，不创建目录。

    builder-owned pip download cache, reused across builds and CI runs."""
    return CACHE / "pip"


def target_runtime_dir(target: Target) -> Path:
    """返回选定提供方的目标 runtime 根目录。"""
    return runtime_spec(target).root


def work_dir() -> Path:
    """按应用绝对路径和目标 Python 隔离工作状态；下载缓存仍共享。"""
    identity = hashlib.sha256(str(app_dir().resolve()).encode()).hexdigest()[:20]
    return build_dir() / "apps" / identity / python_version()


def staging_dir(target: Target) -> Path:
    """返回按目标隔离的构建暂存目录。"""
    return work_dir() / "staging" / target.key


def publish_dir(target: Target) -> Path:
    """返回按目标及进程区分的候选包目录，避免直接改写已发布包。

    Assembly tree for a bundle, unique per build.

    A bundle carries a working interpreter, and the editor resolves every
    ``python`` it finds under the workspace by running it, so a bundle must
    never be assembled in the published path. The per-build name also keeps a
    path the editor has already resolved from pointing at a later build's tree.
    """
    return work_dir() / "publish" / f"{target.key}.{os.getpid()}"


def wheel_dir(target: Target) -> Path:
    """返回目标依赖 wheel 的存放目录。"""
    return work_dir() / "wheels" / target.key


def pbs_sdk_dir(target: Target) -> Path:
    """返回目标 SDK 路径；名称不限定运行时提供方。"""
    return runtime_spec(target).sdk_root


def target_extension_suffix(target: Target, python_major_minor: str, abi_tag: str) -> str:
    """根据目标平台和 Python ABI 生成扩展后缀，禁止使用宿主后缀。"""
    digits = python_major_minor.replace(".", "")
    if target.os == "windows":
        return f".{abi_tag}-{target.extension_platform}.pyd"
    if target.os == "linux":
        return f".cpython-{digits}-{target.extension_platform}.so"
    return f".cpython-{digits}-darwin.so"


def validate_build_python_version(version_info=None) -> None:
    """构建宿主最低 Python 3.10；目标 ABI 由 runtime 独立决定。"""
    info = version_info or sys.version_info
    if (int(info.major), int(info.minor)) < (3, 10):
        raise RuntimeError("Build Python 3.10 or newer is required")


def python_executable() -> Path:
    """依次查找显式 BUILDER_PYTHON、应用 venv、当前解释器及 PATH。"""
    # 保留 venv 的符号链接入口；解析到基础解释器会丢失虚拟环境依赖。
    explicit = os.environ.get("BUILDER_PYTHON")
    if explicit:
        return Path(explicit).expanduser().absolute()
    local = app_dir() / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
    if local.exists():
        return local.absolute()
    current = Path(sys.executable).absolute()
    if current.exists():
        return current
    for name in ("python", "python3"):
        found = shutil.which(name)
        if found:
            return Path(found).absolute()
    raise RuntimeError("No development Python found. Set BUILDER_PYTHON or install Python.")


def require_local_python() -> Path:
    """运行开发解释器探针并检查 Cython 的外部版本要求。"""
    path = python_executable()
    if not path.exists():
        raise RuntimeError(f"Development Python not found: {path}")
    probe = subprocess.run(
        [str(path), "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"],
        capture_output=True, text=True, check=True,
    ).stdout.strip().split()
    if len(probe) != 2:
        raise RuntimeError(f"Could not determine development Python version: {path}")
    int(probe[0]), int(probe[1])  # 保留版本字段的整数校验。
    return path


def runtime_executable(target: Target) -> Path:
    """查找目标 runtime 自身解释器；Windows PBS 使用 embeddable 平铺布局。

    Locate the target runtime's own interpreter, when it is present locally."""
    root = runtime_spec(target).root
    if target.os == "windows" and runtime_provider() == "pbs":
        executable = root / "python.exe"
        if not executable.is_file():
            raise RuntimeError(f"Windows embeddable interpreter missing: {executable}")
        return executable
    return _find_target_executable(root, target)


def host_description() -> str:
    """返回用于诊断的系统、架构及宿主 Python 版本。"""
    return f"{platform.system()} {platform.machine()} Python {platform.python_version()}"


def _find_target_executable(root: Path, target: Target) -> Path:
    """优先查找常见 runtime 布局，再递归查找目标解释器；找不到时报错。"""
    names = ["python.exe", "python3.exe"] if target.os == "windows" else [
        f"python{python_version()}", f"python{'.'.join(python_version().split('.')[:2])}", "python3", "python"
    ]
    candidates = []
    for name in names:
        candidates.extend((root / "bin" / name, root / "install" / "bin" / name))
    for candidate in candidates:
        if candidate.exists():
            return candidate
    for name in names:
        for candidate in root.rglob(name):
            if candidate.is_file():
                return candidate
    raise RuntimeError(f"Target Python executable not found under {root}")


def _find_target_include(sdk_root: Path) -> Path:
    """查找含 Python.h 的 SDK include 目录；无法定位时抛出 RuntimeError。"""
    for candidate in (
        sdk_root / "python" / "include",
        sdk_root / "python" / "install" / "include",
        sdk_root / "include",
        sdk_root / "install" / "include",
    ):
        if candidate.exists() and (candidate / "Python.h").exists():
            return candidate
    matches = sorted(p.parent for p in sdk_root.rglob("Python.h"))
    if matches:
        return matches[0]
    raise RuntimeError(f"Target Python include directory not found under {sdk_root}")



def build_config() -> dict:
    """读取构建并发及增量缓存配置。"""
    value = builder_config().get("build", {})
    if not isinstance(value, dict):
        raise RuntimeError("Configuration section must be a table")
    return value


def build_jobs() -> int:
    """返回正并发数；零或缺省使用 CPU 数，负数和非整数配置报错。

    How many Cython/compiler invocations may run at the same time.

    Each module is translated and compiled by its own process and the work is
    CPU-bound, so a sequential rebuild costs the sum of every file. ``jobs = 0``
    (the default) uses one job per CPU.
    """
    value = build_config().get("jobs")
    if value is None or value == "":
        return max(1, os.cpu_count() or 1)
    if type(value) is not int:
        raise RuntimeError("[tool.builder.build].jobs must be an integer")
    jobs = value
    if jobs == 0:
        return max(1, os.cpu_count() or 1)
    if jobs < 0:
        raise RuntimeError("[tool.builder.build].jobs must not be negative")
    return jobs


def incremental_build_enabled() -> bool:
    """读取增量构建开关；必须为布尔值。

    Whether a module that did not change reuses its cached build output."""
    value = build_config().get("incremental", True)
    if not isinstance(value, bool):
        raise RuntimeError("[tool.builder.build].incremental must be a boolean")
    return value
