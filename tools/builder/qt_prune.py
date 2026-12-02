#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :qt_prune.py
@时间    :2026/10/01 07:56:20
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :根据应用导入与显式配置裁剪 Qt 负载。动态导入与 QML 插件需显式保留。

A PySide6 install ships every Qt module, and QtWebEngineCore alone is roughly
450 MB of Chromium. Other packagers look smaller because they only bundle the Qt
modules the application imports; builder does the same here:

1. read the Qt modules ``app/src`` imports, whichever binding it names and
   whether it names the binding directly or through ``utils.qt_compat``;
2. ask the target runtime which modules that pulls in transitively;
3. drop every other Qt wrapper module, Qt library and Qt plugin category.

The result is validated by the build's own Qt smoke test, which imports the
application and opens a real window in the packaged bundle.
'''

from __future__ import annotations

from .fs import unlink_missing

import ast
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path

from .config import app_dir, Target, host_target, optimize_config, runtime_executable, runtime_provider
from .native.deps import dependency_names

WRAPPER_SUFFIXES = {".so", ".pyd"}

# Every supported Qt binding. The pruning pipeline detects which one the
# application uses from its imports and site-packages layout, then applies the
# same module/plugin/translation policy per binding.
BINDINGS = ("PySide6", "PyQt6", "PySide2", "PyQt5")

# The binding-neutral shim the application imports Qt through. It forwards every
# ``Qt<Module>`` name it is asked for to the detected binding, so an import from
# it names a Qt module exactly as directly as a binding import does. Miss this
# and the scanner sees no Qt usage at all, which silently keeps the full 665 MB
# payload instead of failing. ``test_qt_compat_module_exists`` keeps this name
# and the application module in step.
QT_COMPAT_MODULE = "utils.qt_compat"

# A Qt submodule name: QtCore, QtWidgets, QtNetwork. Qt class names do not
# match — QtCore.Qt and QApplication are not modules.
QT_SUBMODULE = re.compile(r"^Qt[A-Za-z0-9_]+$")


def detect_binding(site: Path) -> str | None:
    """按优先顺序识别 site-packages 中的 Qt binding，缺失返回 None。

    The Qt binding present in this site-packages, in preference order."""
    for binding in BINDINGS:
        if (site / binding).is_dir():
            return binding
    return None


def _imported_modules(path: Path) -> set[str]:
    """解析 Python AST 中的导入名称；源码语法错误阻止裁剪。

    Dotted paths of every module this source file imports.

    ``import a.b`` contributes ``a.b``; ``from a.b import c`` contributes both
    ``a.b`` and ``a.b.c``, because that form imports the module ``c`` when one
    exists. Reading the import statements instead of matching text keeps a
    parenthesised multi-line import from being invisible.
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=str(path))
    except SyntaxError as exc:
        raise RuntimeError(f"Qt pruning: cannot parse {path}: {exc}") from exc

    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
    return modules


def _qt_module_of_import(dotted: str) -> str | None:
    """从直接 binding 或统一适配层导入中提取 Qt 子模块名称。

    The Qt submodule an imported dotted path refers to, or None.

    Both shapes collapse to the same answer: ``PySide6.QtWidgets`` names the
    submodule directly, and ``utils.qt_compat.QtWidgets`` names it through the
    shim. Everything after the first match is a class or attribute, not a
    module.
    """
    parts = dotted.split(".")
    if parts[0] == QT_COMPAT_MODULE.split(".")[0] and ".".join(parts[:2]) == QT_COMPAT_MODULE:
        candidates = parts[2:]
    elif parts[0] in BINDINGS:
        candidates = parts[1:]
    else:
        return None
    for part in candidates:
        if QT_SUBMODULE.match(part):
            return part
    return None

# Plugin categories every Qt application needs at runtime.
BASE_PLUGIN_CATEGORIES = {
    "platforms", "styles", "imageformats", "iconengines",
    "platforminputcontexts", "generic", "networkinformation",
}
# Plugin categories that only matter for specific Qt modules.
MODULE_PLUGIN_CATEGORIES = {
    "QtNetwork": {"tls"},
    "QtSql": {"sqldrivers"},
    "QtMultimedia": {"multimedia"},
    "QtLocation": {"position", "geoservices"},
    "QtSerialBus": {"canbus"},
    "QtSensors": {"sensors"},
    "QtTextToSpeech": {"texttospeech"},
    "QtScxml": {"scxmldatamodel"},
    "QtDesigner": {"designer"},
    "QtWebEngineCore": {"webview"},
    "QtQuick": {"renderplugins"},
    "Qt3DRender": {"sceneparsers", "geometryloaders", "renderers", "assetimporters"},
    "QtQuick3DRuntimeRender": {"sceneparsers", "geometryloaders", "renderers", "assetimporters"},
}
# Developer tooling that is never part of a runtime payload. Missing entries
# are ignored, so the list covers the union of the supported platforms.
TOOLING_ENTRIES = {
    "Assistant.app", "Designer.app", "Linguist.app",
    "assistant", "designer", "linguist",
    "qmlls", "qmllint", "qmlformat", "qmlimportscanner", "qmltyperegistrar",
    "qmlcachegen", "qmlscene", "qmltestrunner", "qmlprofiler", "qmlpreview",
    "qmlplugindump", "lupdate", "lrelease", "lconvert",
    "balsam", "balsamui", "qsb", "svgtoqml", "uic", "rcc", "qtdiag", "qtpaths",
    "typesystems",
}
QML_MODULE_PREFIXES = ("QtQml", "QtQuick")
# Plugins worth keeping even though they pull in an extra Qt module: SVG icons
# are ubiquitous in modern applications.
PLUGIN_KEEP_EXCEPTIONS = ("qsvg", "qsvgicon")
# Translation families that belong to developer tooling, never to a running app.
TOOLING_TRANSLATION_PREFIXES = ("assistant_", "designer_", "linguist_", "qt_help_")
# Images Qt loads by name rather than through an import. The dependency closure
# can never see them, so the reachability rule would delete them: the software
# OpenGL fallback is the one that matters, because a machine without a usable
# GL driver still has to be able to start the application.
# The software OpenGL fallback is loaded by name at runtime, never through an
# import table, so the reachability rule can never see it. A machine without a
# usable GL driver needs it to start the GUI; an application that does not want
# to carry the ~20 MB DLL can opt out with ``qt_software_opengl = false``.
SOFTWARE_OPENGL_DLL = "opengl32sw.dll"
PAYLOAD_KEEP_NAMES = frozenset({SOFTWARE_OPENGL_DLL})

# Platform plugins a desktop application may need, named by Qt's plugin base
# name (the leading ``q``/``lib`` and the extension are ignored when matching).
# One list covers every supported host: a wheel only ships the plugins for its
# own platform, so this keeps Windows, Linux and macOS payloads correct without
# host-specific rules. ``offscreen`` is the plugin the headless smoke test uses.
DEFAULT_PLATFORM_PLUGINS = ("windows", "cocoa", "xcb", "wayland", "offscreen")

# MSVC runtime DLLs shipped by the shiboken wheel for its C++ tooling. No Python
# extension in the bundle links them (they only reference each other), and the
# reference deployment omits them.
REDUNDANT_MSVC_RUNTIME = frozenset({"vcamp140.dll", "concrt140.dll", "vcomp140.dll"})

# Directories inside a binding package that belong to its development tooling,
# not to the runtime payload. PySide2 spells the documentation directory
# ``docs``; the PySide6 wheels ship ``doc`` on every platform. Headers and the
# CMake package files are build inputs too: no import, plugin or translation
# can load them at runtime.
BINDING_TOOLING_DIRECTORIES = ("docs", "doc", "scripts", "support")
BINDING_BUILD_DIRECTORIES = ("include", "lib")
SHIBOKEN_PACKAGES = {"PySide2": "shiboken2", "PySide6": "shiboken6"}


@dataclass(frozen=True)
class _QtLayout:
    """Where a Qt binding wheel keeps the parts of the Qt payload.

    The wheel flavours disagree, and every consumer of the payload has to agree
    with them:

    * POSIX PySide wheels (Linux, macOS) nest everything under ``PySide6/Qt``
      -- the libraries in ``Qt/lib``, plus ``plugins``, ``qml``,
      ``translations``, ``metatypes`` and ``libexec``.
    * PyQt wheels nest the same payload under ``PyQt6/Qt6`` (or
      ``PyQt5/Qt5``) on every platform, so the directory name follows the Qt
      major version rather than the host.
    * Windows PySide wheels put the Qt DLLs, the Python extension modules and
      the tooling directly in the package root and keep only ``plugins``,
      ``qml``, ``translations`` and ``metatypes`` beside them. There is no
      ``Qt`` directory at all, so the POSIX paths silently match nothing and
      pruning becomes a no-op.
    """

    root: Path
    """The directory holding ``plugins``, ``qml`` and the Qt libraries."""

    libraries: tuple[Path, ...]
    """Directories the reachability lookup indexes."""

    library_names: str | None
    """fnmatch pattern selecting the entries the reachability rule may delete.

    ``None`` means every entry, which is what the POSIX ``Qt/lib`` and
    ``Qt/bin`` directories hold. The Windows package root is not a library
    directory: it also contains the importable extension modules, the launcher
    helper and the packaging metadata, so only its DLLs are eligible.
    """

    tooling_suffixes: tuple[str, ...]
    """Suffixes the platform appends to the names in ``TOOLING_ENTRIES``."""

    plugins: Path
    qml: Path
    translations: Path
    metatypes: Path | None
    helpers: tuple[Path, ...]
    """Files belonging to a Qt module rather than to tooling: the WebEngine
    helper process, which lives in ``Qt/libexec`` on POSIX and in the package
    root on Windows."""

    qml_helpers: tuple[str, ...]
    """Glob patterns for shiboken's QML bridge library."""


def _qt_payload_root(package: Path) -> Path | None:
    """识别 Qt、Qt5、Qt6 嵌套负载目录；平铺 Windows 布局返回 None。

    The directory a binding keeps its Qt payload in, or None for the flat
    Windows PySide layout.

    PySide POSIX wheels use ``Qt``; PyQt wheels use ``Qt5``/``Qt6`` on every
    platform. Treating only ``Qt`` as nested made a PyQt POSIX tree look like a
    Windows one, so the plugin, QML and translation paths all pointed at
    directories that do not exist and pruning silently removed nothing.
    """
    for name in ("Qt", "Qt5", "Qt6"):
        candidate = package / name
        if candidate.is_dir():
            return candidate
    return None


def _qt_layout(pyside: Path, binding: str) -> _QtLayout:
    # The QML bridge helper name follows the binding: pyside6qml / pyside2qml
    # for the official bindings, qmlpy / qmlpy3 style for PyQt.
    """按 binding 和平台布局描述库、插件、QML、翻译和辅助程序位置。"""
    if binding == "PySide2":
        qml_helpers = ("libpyside2qml*",)
    elif binding == "PyQt5":
        qml_helpers = ("qmlpy*",)
    elif binding == "PyQt6":
        qml_helpers = ("qmlpy*",)
    else:
        qml_helpers = ("libpyside6qml*",)
    nested = _qt_payload_root(pyside)
    if nested is not None:
        return _QtLayout(
            root=nested,
            libraries=tuple(path for path in (nested / "lib", nested / "bin") if path.is_dir()),
            library_names=None,
            tooling_suffixes=("",),
            plugins=nested / "plugins",
            qml=nested / "qml",
            translations=nested / "translations",
            metatypes=nested / "metatypes",
            helpers=(nested / "libexec",),
            qml_helpers=qml_helpers,
        )
    return _QtLayout(
        root=pyside,
        libraries=(pyside,),
        library_names="*.dll",
        tooling_suffixes=("", ".exe"),
        plugins=pyside / "plugins",
        qml=pyside / "qml",
        translations=pyside / "translations",
        metatypes=pyside / "metatypes",
        helpers=(pyside / "QtWebEngineProcess.exe",),
        qml_helpers=("pyside6qml.abi3.dll", "pyside6qml.abi3.lib") if binding == "PySide6" else qml_helpers,
    )


@dataclass(frozen=True)
class _QtPayloadOptions:
    """Optional Qt payload cuts, all opt-in through ``[tool.builder.optimize]``.

    ``None`` in an allowlist means "keep everything", which keeps every default
    build byte-for-byte compatible with the previous policy. ``qt = "all"``
    still disables pruning entirely; these options refine what a pruned payload
    keeps.
    """

    software_opengl: bool = True
    locales: frozenset[str] | None = None
    image_formats: frozenset[str] | None = None
    platforms: frozenset[str] | None = frozenset(DEFAULT_PLATFORM_PLUGINS)

    @property
    def keep_names(self) -> frozenset[str]:
        """按软件 OpenGL 选项返回必须额外保护的负载名称。"""
        return PAYLOAD_KEEP_NAMES if self.software_opengl else frozenset()


def _qt_option_list(value, name: str, default: tuple[str, ...] | None) -> frozenset[str] | None:
    """解析全部保留或字符串白名单；拒绝空项与错误类型。

    Parse ``"all"`` or an allowlist of names; ``None`` keeps everything."""
    if value is None:
        return frozenset(default) if default is not None else None
    if isinstance(value, str):
        text = value.strip()
        if text.lower() in {"all", "*"}:
            return None
        if not text:
            raise RuntimeError(f"[tool.builder.optimize].{name} must not be empty")
        return frozenset({text})
    if isinstance(value, (list, tuple)):
        if not value or any(not isinstance(item, str) or not item.strip() for item in value):
            raise RuntimeError(
                f"[tool.builder.optimize].{name} must be a non-empty array of strings"
            )
        return frozenset(item.strip() for item in value)
    raise RuntimeError(
        f"[tool.builder.optimize].{name} must be 'all' or an array of strings"
    )


def _qt_option_bool(value, name: str, default: bool) -> bool:
    """读取布尔裁剪选项；缺省采用默认值，其他类型报错。"""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    raise RuntimeError(f"[tool.builder.optimize].{name} must be true or false")


def _payload_options() -> _QtPayloadOptions:
    """在任何删除前校验 Qt 插件、语言及软件 OpenGL 保留规则。

    The configured optional Qt cuts, validated before a single file goes."""
    cfg = optimize_config()
    return _QtPayloadOptions(
        software_opengl=_qt_option_bool(cfg.get("qt_software_opengl"), "qt_software_opengl", True),
        locales=_qt_option_list(cfg.get("qt_locales"), "qt_locales", None),
        image_formats=_qt_option_list(cfg.get("qt_image_formats"), "qt_image_formats", None),
        platforms=_qt_option_list(cfg.get("qt_platforms"), "qt_platforms", DEFAULT_PLATFORM_PLUGINS),
    )


def _plugin_name(name: str) -> str:
    """剥离平台库前后缀和 q 前缀，得到跨平台插件匹配名。

    A Qt plugin name without its path, extension, ``lib`` prefix or ``q``.

    Qt spells the same plugin ``qwindows.dll`` on Windows, ``libqcocoa.dylib``
    on macOS and ``libqxcb.so`` on Linux. Normalizing all three shapes lets one
    allowlist drive every platform.
    """
    stem = Path(name).name
    lowered = stem.lower()
    for suffix in (".dll", ".dylib", ".so", ".pyd"):
        if lowered.endswith(suffix):
            stem = stem[: -len(suffix)]
            break
    lowered = stem.lower()
    if lowered.startswith("lib"):
        stem = stem[3:]
        lowered = lowered[3:]
    if lowered.startswith("q"):
        stem = stem[1:]
    return stem.lower()


def _allowed_plugin(name: str, allowed: frozenset[str] | None) -> bool:
    """使用白名单 glob 及前缀匹配插件；None 表示全部保留。

    Whether ``name`` matches an allowlist entry, with prefix matching.

    Prefix matching is what lets ``wayland`` cover ``qwayland-egl`` and
    ``qwayland-generic`` while still keeping the list readable. A glob entry is
    accepted as-is, so ``qt_image_formats = ["jp*"]`` also works.
    """
    if allowed is None:
        return True
    key = _plugin_name(name)
    for pattern in allowed:
        token = _plugin_name(pattern)
        if token and (fnmatch(key, token) or fnmatch(key, token + "*")):
            return True
    return False


def _translation_locale(name: str) -> str | None:
    """从 qtbase 或 qt 翻译文件名提取 locale；不识别的系列返回 None。

    The locale part of ``qtbase_zh_CN.qm`` / ``qt_zh_CN.qm``."""
    stem = Path(name).stem
    for prefix in ("qtbase_", "qt_"):
        if stem.startswith(prefix):
            return stem[len(prefix):]
    return None


def _allowed_locale(name: str, allowed: frozenset[str] | None) -> bool:
    """匹配完整 locale、语言族或 glob；None 表示保留所有翻译。

    Whether a translation file serves one of the configured locales.

    An exact locale (``zh_CN``) keeps only that variant; a bare language
    (``zh``) also keeps ``zh_TW`` and the other regional variants. A glob entry
    is matched against the locale itself.
    """
    if allowed is None:
        return True
    locale = _translation_locale(name)
    if not locale:
        return False
    for pattern in allowed:
        token = pattern.strip()
        if any(char in token for char in "*?["):
            if fnmatch(locale, token):
                return True
        elif locale == token or locale.startswith(token + "_"):
            return True
    return False


def used_qt_modules(source_root: Path | None = None) -> set[str]:
    """扫描应用源码，收集静态可见的 Qt 模块导入。

    Qt modules referenced by the application's own Python sources."""
    root = source_root or (app_dir() / "src")
    modules: set[str] = set()
    for path in sorted(root.rglob("*.py")):
        for dotted in _imported_modules(path):
            module = _qt_module_of_import(dotted)
            if module:
                modules.add(module)
    return modules


def _runtime_closure(site: Path, target: Target, modules: set[str]) -> set[str] | None:
    """用本机目标解释器导入模块并报告实际闭包；无法运行返回 None，运行失败报错。

    Import the modules with the target runtime and return what it loaded.

    ``None`` means the target interpreter cannot run on this host, so the
    closure is unknown and the caller keeps its requested modules untouched
    rather than guessing.

    An interpreter that does start and still fails is reported as an error. Its
    partial closure is a trap: importing QtWidgets alone never mentions QtCore
    and QtGui, so the payload those two provide is deleted and the bundle only
    breaks in the packaged smoke run, far away from the cause.
    """
    python = _native_runtime_python(target)
    if python is None:
        return None
    binding = detect_binding(site) or "PySide6"
    script = (
        "import importlib, json, sys\n"
        f"for name in {sorted(modules)!r}:\n"
        f"    importlib.import_module('{binding}.' + name)\n"
        f"print(json.dumps(sorted(m for m in sys.modules if m.startswith('{binding}.'))))\n"
    )
    # The probe has to import from the staged payload, and nothing else about
    # the child environment is this function's business. A hand-built
    # environment block is not a smaller version of the host's: on Windows the
    # target interpreter dies in preinit without SystemRoot
    # ("_Py_HashRandomization_Init: failed to get random numbers to initialize
    # Python"), so every Windows host build with qt = "imports" failed here
    # before the launcher was even configured. Inherit the host environment and
    # override only the two variables the probe actually needs, the way every
    # other subprocess in the build tool does.
    env = dict(os.environ)
    env["PYTHONPATH"] = str(site)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    probe = subprocess.run([str(python), "-c", script], capture_output=True, text=True, check=False, env=env)
    requested = ", ".join(sorted(modules))
    if probe.returncode != 0:
        detail = probe.stderr.strip() or probe.stdout.strip() or "(no output)"
        raise RuntimeError(f"Qt pruning: {python} cannot import {requested}:\n{detail}")
    try:
        loaded = json.loads(probe.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise RuntimeError(f"Qt pruning: {python} printed no {binding} module list for {requested}")
    return {name.split(".", 1)[1] for name in loaded if name.count(".") == 1}


def _native_runtime_python(target: Target) -> Path | None:
    """返回宿主可运行的目标解释器；Windows PBS 使用完整 SDK 进行探针。

    The target interpreter, when this host can execute it."""
    if target != host_target():
        return None
    if target.os == "windows" and runtime_provider() == "pbs":
        # python.org's embed _pth ignores PYTHONPATH. Use the PBS SDK's
        # full interpreter only for this build-time import-closure probe.
        from .runtime import sdk_info

        return Path(sdk_info(target)["python_executable"])
    try:
        return runtime_executable(target)
    except RuntimeError:
        return None


def configured_modules(target: Target, site: Path) -> set[str] | None:
    """结合配置、源码导入和运行时闭包决定保留模块；未知闭包时保留全部。

    Qt modules to keep, or None when the whole payload stays."""
    value = optimize_config().get("qt", "all")
    if isinstance(value, str):
        setting = value.strip().lower()
        if setting in {"all", ""}:
            return None
        if setting != "imports":
            raise RuntimeError("[tool.builder.optimize].qt must be 'all', 'imports', or an array of Qt module names")
        requested = used_qt_modules()
        if not requested:
            print(f"Qt pruning: {app_dir() / 'src'} does not reference a Qt binding, keeping the full Qt payload")
            return None
    elif isinstance(value, list):
        requested = {str(item).strip() for item in value if str(item).strip()}
        if not requested:
            raise RuntimeError("[tool.builder.optimize].qt must not be an empty array")
    else:
        raise RuntimeError("[tool.builder.optimize].qt must be 'all', 'imports', or an array of Qt module names")

    closure = _runtime_closure(site, target, requested)
    if closure is None:
        # Without the target interpreter the closure cannot be computed, and a
        # guessed subset is what deletes the Qt libraries the application loads
        # indirectly. Keeping the payload whole costs size, never correctness.
        print(f"Qt pruning: cannot run the {target.key} runtime on this host, keeping the full Qt payload")
        return None
    return closure


def _wrapper_modules(pyside: Path) -> dict[str, Path]:
    """索引 binding 根目录的 Qt Python 原生包装模块。"""
    return {
        path.name.split(".", 1)[0]: path
        for path in sorted(pyside.iterdir())
        if path.is_file() and path.suffix in WRAPPER_SUFFIXES and path.name.startswith("Qt")
    }


def _framework_binary(entry: Path) -> Path | None:
    """定位 framework 的 Versions/A 主镜像；不符合布局时返回 None。"""
    if not entry.is_dir() or not entry.name.endswith(".framework"):
        return None
    binary = entry / "Versions" / "A" / entry.name[: -len(".framework")]
    return binary if binary.exists() else None


def _library_index(layout: _QtLayout) -> dict[str, list[Path]]:
    """按加载名称索引 Qt 库及 framework，供闭包遍历使用。"""
    index: dict[str, list[Path]] = {}
    for directory in layout.libraries:
        for entry in sorted(directory.iterdir()):
            binary = _framework_binary(entry)
            if binary is not None:
                index.setdefault(binary.name.lower(), []).append(binary)
                continue
            if not (entry.is_file() or entry.is_symlink()):
                continue
            if layout.library_names and not fnmatch(entry.name, layout.library_names):
                continue
            index.setdefault(entry.name.lower(), []).append(entry)
    return index


def _qt_module_of(dependency: str) -> str | None:
    """把原生加载名称映射到 Qt 模块；系统 framework 不属于 Qt。

    Map a load path back to its Qt module name, or None when it is not Qt.

    System frameworks such as ``CoreVideo.framework`` or ``IOSurface.framework``
    are not Qt modules: treating them as such would drop plugins (for example
    the cocoa platform plugin) merely because they link a system framework the
    wrapper closure never mentions.
    """
    if ".framework/" in dependency:
        name = dependency.split(".framework/", 1)[0].rsplit("/", 1)[-1]
        return name if name.startswith("Qt") else None
    base = Path(dependency).name
    match = re.match(r"^(?:lib)?(Qt[56]?[A-Za-z0-9_]+?)(?:\.[0-9.]+)?(?:\.so.*|\.dylib|\.dll)?$", base)
    if not match:
        return None
    name = match.group(1)
    if name.startswith("Qt6") or name.startswith("Qt5"):
        return "Qt" + name[3:]
    return name if name.startswith("Qt") else None


def _reachable_libraries(layout: _QtLayout, roots: list[Path]) -> tuple[set[Path], set[str]]:
    """从包装模块和插件根遍历原生依赖，返回可达 Qt 库及模块集合。

    Qt libraries reachable from ``roots``, plus the modules they belong to."""
    index = _library_index(layout)
    kept: set[Path] = set()
    modules: set[str] = set()
    queue = list(roots)
    while queue:
        current = queue.pop()
        for name in dependency_names(current):
            module = _qt_module_of(name)
            if module:
                modules.add(module)
            for candidate in index.get(Path(name).name.lower(), ()):
                if candidate not in kept:
                    kept.add(candidate)
                    queue.append(candidate)
    return kept, modules


def prune(site: Path, target: Target, modules: set[str] | None = None) -> dict[str, int] | None:
    """按已验证保留规则裁剪 Qt 负载并返回计数；关闭裁剪或未发现 binding 时跳过。

    Drop Qt payload the application does not need; returns removal counters.

    ``modules`` defaults to the configured policy (``[tool.builder.optimize].qt``).
    """
    binding = detect_binding(site)
    if binding is None:
        return None
    pyside = site / binding
    if modules is None:
        modules = configured_modules(target, site)
    if modules is None:
        return None

    counters = {"files": 0, "dirs": 0, "bytes": 0}
    layout = _qt_layout(pyside, binding)
    qt_root = layout.root
    options = _payload_options()

    def size_of(path: Path) -> int:
        """统计待删除负载字节数；文件已消失时计零。"""
        if path.is_file() or path.is_symlink():
            try:
                return path.stat().st_size
            except OSError:
                return 0
        return sum(child.stat().st_size for child in path.rglob("*") if child.is_file())

    def drop(path: Path) -> None:
        """删除一个负载文件或目录，并累加删除项及字节计数。"""
        if not path.exists() and not path.is_symlink():
            return
        counters["bytes"] += size_of(path)
        counters["dirs" if path.is_dir() and not path.is_symlink() else "files"] += 1
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            unlink_missing(path)

    # PySide ships each non-importable tool twice: once bare and once under a
    # binding-prefixed name. PySide2 comes with ``lupdate.exe`` beside
    # ``pyside2-lupdate.exe``, and PySide6 spells the same pair with its prefix.
    # The prefixed copy is a full build of the same tool, and it links the Qt
    # modules that tool needs rather than the ones the application imports
    # (lupdate reads Qt5Xml), so the reachability sweep would remove those
    # libraries while leaving this executable behind: the native dependency
    # closure then refuses the whole bundle over a dangling Qt5Xml.dll. The bare
    # name is not enough, and a toolkit tool is never runtime payload.
    tooling_prefix = binding.lower() + "-"
    for name in TOOLING_ENTRIES:
        for suffix in layout.tooling_suffixes:
            drop(pyside / f"{name}{suffix}")
            drop(pyside / f"{tooling_prefix}{name}{suffix}")
    if layout.metatypes is not None:
        drop(layout.metatypes)
    for helper in layout.helpers:
        drop(helper)

    # Build-time material that ships beside the runtime payload: C++
    # documentation, the genpyi/tool wrappers and the import libraries. None of
    # it is imported, dlopen'd or read by a running application.
    for name in BINDING_TOOLING_DIRECTORIES + BINDING_BUILD_DIRECTORIES:
        drop(pyside / name)
    for entry in sorted(pyside.glob("*.lib")):
        drop(entry)
    shiboken_name = SHIBOKEN_PACKAGES.get(binding)
    if shiboken_name:
        shiboken = site / shiboken_name
        if shiboken.is_dir():
            for name in BINDING_TOOLING_DIRECTORIES + BINDING_BUILD_DIRECTORIES:
                drop(shiboken / name)
            for entry in sorted(shiboken.glob("*.lib")):
                drop(entry)
            # Only the MSVC runtime the extension modules actually link stays;
            # the OpenMP/AMP/Concurrency runtimes are tooling leftovers.
            for entry in sorted(shiboken.iterdir()):
                if entry.is_file() and entry.name.lower() in REDUNDANT_MSVC_RUNTIME:
                    drop(entry)

    # C++ headers and the example tree are build/documentation payload: no
    # import, plugin or translation can load them at runtime. The WebEngine
    # resources (ICU data and .pak files, ~15 MB on Windows) belong to
    # QtWebEngineCore alone, so they go whenever that module is not imported.
    for name in ("examples", "include"):
        drop(pyside / name)
        drop(qt_root / name)
    if "QtWebEngineCore" not in modules:
        drop(qt_root / "resources")

    wrappers = _wrapper_modules(pyside)
    keep_wrappers = [path for name, path in wrappers.items() if name in modules]
    for name, path in wrappers.items():
        if name not in modules:
            drop(path)
            # The type stub describes a wrapper that is no longer shipped.
            drop(pyside / f"{name}.pyi")

    keep_categories = set(BASE_PLUGIN_CATEGORIES)
    for name in modules:
        keep_categories.update(MODULE_PLUGIN_CATEGORIES.get(name, set()))
    plugins = layout.plugins
    if plugins.is_dir():
        for category in sorted(plugins.iterdir()):
            if category.name not in keep_categories:
                drop(category)

    # A plugin is only usable when every Qt module it links is still present.
    # This drops the virtual-keyboard input context (QtQml/QtQuick) and the PDF
    # image format (QtPdf) without guessing categories by hand.
    wrapper_libraries, allowed_modules = _reachable_libraries(layout, keep_wrappers)
    keep_plugins: list[Path] = []
    if plugins.is_dir():
        for plugin in sorted(path for path in plugins.rglob("*") if path.is_file()):
            needed = {name for dep in dependency_names(plugin)
                      for name in [_qt_module_of(dep)] if name}
            category = plugin.parent.name
            # Image formats and the SVG icon engine are chosen explicitly: Qt
            # loads them by MIME type, so an import never names them. Keeping
            # only the formats the application can display is the difference
            # between the full ~1.6 MB set and a few hundred kilobytes.
            if category in {"imageformats", "iconengines"} and not _allowed_plugin(
                plugin.name, options.image_formats
            ):
                drop(plugin)
            # Platform plugins decide whether the application starts at all, so
            # their category is kept regardless of extra dependencies. The
            # allowlist drops the non-desktop and streaming platforms:
            # ``qdirect2d``/``qminimal`` are fallbacks nothing selects, and
            # qwebgl drags QtQuick/QtQml (and their DLLs) into the payload.
            # ``qoffscreen`` stays because the headless smoke test needs it.
            elif "platforms" in plugin.parts:
                if "qwebgl" in plugin.name.lower() or not _allowed_plugin(
                    plugin.name, options.platforms
                ):
                    drop(plugin)
                else:
                    keep_plugins.append(plugin)
            elif needed <= allowed_modules or any(
                token in plugin.name for token in PLUGIN_KEEP_EXCEPTIONS
            ):
                keep_plugins.append(plugin)
            else:
                drop(plugin)

    plugin_libraries, _ = _reachable_libraries(layout, keep_plugins)
    reachable = wrapper_libraries | plugin_libraries
    for directory in layout.libraries:
        for entry in sorted(directory.iterdir()):
            binary = _framework_binary(entry)
            if binary is not None:
                if binary not in reachable:
                    drop(entry)
                continue
            if layout.library_names and not fnmatch(entry.name, layout.library_names):
                continue
            if entry.name.lower() in options.keep_names:
                continue
            if entry not in reachable:
                drop(entry)

    if not any(name.startswith(QML_MODULE_PREFIXES) for name in modules):
        drop(layout.qml)
        # shiboken's QML helper library is only used by the QML wrapper modules.
        for pattern in layout.qml_helpers:
            for helper in sorted(pyside.glob(pattern)):
                drop(helper)

    # Only Qt's own widget strings are useful to a running application; tooling
    # and unused-module translations are dead weight.
    translations = layout.translations
    if translations.is_dir():
        for entry in sorted(translations.iterdir()):
            name = entry.name
            # Only Qt's own widget strings are useful to a running application.
            # Tooling translations are always dead weight; a locale allowlist
            # then keeps just the languages the application ships with, turning
            # the ~4.7 MB wheel translation set into one or two files.
            keep = (
                (name.startswith("qtbase_") or name.startswith("qt_"))
                and not name.startswith(TOOLING_TRANSLATION_PREFIXES)
                and _allowed_locale(name, options.locales)
            )
            if not keep:
                drop(entry)

    return counters
