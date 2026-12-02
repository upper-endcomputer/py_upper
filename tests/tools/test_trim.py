#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_trim.py
@时间    :2026/10/17 13:37:40
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证删除规则、keep 优先级及裁剪预设。
'''

from __future__ import annotations

from pathlib import Path

import pytest

from builder.trim import TrimPolicy, trim_tree


def _tree(root: Path) -> Path:
    """创建包含嵌套源码、类型桩、示例和头文件的裁剪测试树。"""
    files = {
        "pkg/__init__.py": b"",
        "pkg/module.pyi": b"stub",
        "pkg/nested/deep.pyi": b"stub",
        "pkg/nested/keep.py": b"keep",
        "pkg/examples/demo.py": b"demo",
        "pkg/examples/keep.txt": b"keep",
        "pkg/include/header.h": b"header",
        "pkg/data.txt": b"data",
    }
    for name, payload in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    return root


def test_single_star_does_not_cross_directories(tmp_path):
    """验证单星号仅匹配当前路径层级。"""
    root = _tree(tmp_path / "site-packages")

    trim_tree(root, ["pkg/*.pyi"])

    assert not (root / "pkg" / "module.pyi").exists()
    # The pattern names exactly one directory level, so the nested stub stays.
    assert (root / "pkg" / "nested" / "deep.pyi").exists()


def test_double_star_matches_at_any_depth(tmp_path):
    """验证双星号可匹配任意目录深度但不会删除不匹配文件。"""
    root = _tree(tmp_path / "site-packages")

    trim_tree(root, ["pkg/**/*.pyi"])

    assert not (root / "pkg" / "module.pyi").exists()
    assert not (root / "pkg" / "nested" / "deep.pyi").exists()
    assert (root / "pkg" / "nested" / "keep.py").exists()


def test_a_matched_directory_removes_its_whole_subtree(tmp_path):
    """验证目录规则删除整个子树并准确统计文件、目录和字节数。"""
    root = _tree(tmp_path / "site-packages")

    report = trim_tree(root, ["pkg/examples"])

    assert not (root / "pkg" / "examples").exists()
    assert (root / "pkg" / "include" / "header.h").exists()
    assert report.removed_files == 2
    assert report.removed_dirs == 1
    assert report.removed_bytes == len(b"demo") + len(b"keep")
    assert report.as_dict()["removed_files"] == 2


def test_keep_wins_over_a_parent_removal(tmp_path):
    """验证保留规则优先于父目录删除规则。

    A kept file must survive even when its parent directory is named."""
    root = _tree(tmp_path / "site-packages")

    trim_tree(root, ["pkg"], keep=["pkg/nested/keep.py"])

    assert (root / "pkg" / "nested" / "keep.py").exists()
    assert (root / "pkg" / "nested").is_dir()
    assert not (root / "pkg" / "__init__.py").exists()
    assert not (root / "pkg" / "module.pyi").exists()
    assert not (root / "pkg" / "examples").exists()


def test_a_kept_directory_protects_everything_below_it(tmp_path):
    """验证保留目录会保护其所有后代。"""
    root = _tree(tmp_path / "site-packages")

    trim_tree(root, ["pkg"], keep=["pkg/examples"])

    assert (root / "pkg" / "examples" / "demo.py").exists()
    assert (root / "pkg" / "examples" / "keep.txt").exists()
    assert not (root / "pkg" / "include").exists()


@pytest.mark.parametrize("pattern", [
    "/absolute/path",
    "C:/windows/path",
    "..",
    "../outside",
    "pkg/../outside",
    "pkg//double",
    "  ",
])
def test_patterns_must_stay_relative_to_the_trim_root(pattern):
    """验证裁剪规则不能使用绝对路径或逃出根目录。"""
    with pytest.raises(RuntimeError, match="trim"):
        TrimPolicy.from_config({"site_packages": [pattern]})


def test_policy_accepts_one_pattern_and_merges_command_line_entries():
    """验证单条规则规范化、命令行规则追加及原策略不被修改。"""
    policy = TrimPolicy.from_config({
        "site_packages": "PySide2/resources",
        "runtime": ["**/tkinter"],
        "runtime_keep": ["**/tkinter/keep.py"],
    })

    assert policy.site_packages[-1] == "PySide2/resources"
    assert policy.runtime[-1] == "**/tkinter"
    assert policy.has_site_rules and policy.has_runtime_rules

    merged = policy.merge(site_packages=["PySide2/translations"], runtime_keep=["**/keep.py"])
    assert merged.site_packages[-1] == "PySide2/translations"
    assert merged.runtime_keep == ("**/tkinter/keep.py", "**/keep.py")
    # The configured policy is immutable, so a CLI override cannot leak into it.
    assert policy.site_packages[-1] == "PySide2/resources"

    # A single string is one pattern, not a sequence of characters.
    single = policy.merge(runtime="**/idlelib")
    assert single.runtime[-1] == "**/idlelib"


def test_missing_trim_section_still_applies_the_global_rules():
    """验证缺省配置仍应用安全开发内容裁剪并保留发行元数据。"""
    policy = TrimPolicy.from_config({})

    assert "**/*.dist-info" not in policy.site_packages
    assert "**/*.egg-info" not in policy.site_packages
    assert "**/*.pyi" in policy.site_packages
    assert "PySide*/**/examples" in policy.site_packages
    assert "PySide*/**/include" in policy.site_packages
    assert "PyQt*/**/examples" in policy.site_packages
    assert "PyQt*/**/include" in policy.site_packages
    assert "PySide*/scripts" in policy.site_packages
    assert "PySide*/support" in policy.site_packages
    assert "PySide*/doc" in policy.site_packages
    assert "PySide*/lib" in policy.site_packages
    assert "shiboken*/lib" in policy.site_packages
    assert "shiboken*/include" in policy.site_packages
    assert "**/idlelib" in policy.runtime
    assert "**/test" in policy.runtime
    assert "**/tests" in policy.runtime
    assert "**/include" in policy.runtime
    assert "**/pkgconfig" in policy.runtime
    assert policy.has_site_rules and policy.has_runtime_rules


def test_global_rules_are_not_duplicated_by_presets_or_config():
    """验证全局、预设和显式配置中的重复规则被合并。"""
    policy = TrimPolicy.from_config({
        "preset": "minimal",
        "site_packages": ["**/*.pyi"],
        "runtime": ["**/idlelib"],
    })

    assert policy.site_packages.count("**/*.pyi") == 1
    assert policy.site_packages.count("**/*.dist-info") == 1
    assert policy.runtime.count("**/idlelib") == 1


def test_global_rules_trim_development_payload_and_keep_metadata(tmp_path):
    """验证安全策略移除开发文件而保留应用代码、动态库与包元数据。"""
    root = tmp_path / "site-packages"
    files = {
        "pkg/__init__.py": b"",
        "pkg/module.pyi": b"stub",
        "pkg-1.0.dist-info/METADATA": b"metadata",
        "pkg-1.0.egg-info/PKG-INFO": b"metadata",
        "PySide6/Qt/include/QtCore/qobject.h": b"header",
        "PySide6/Qt/examples/demo.py": b"demo",
        "PySide6/scripts/deploy.py": b"tool",
        "PySide6/support/deprecated.py": b"tool",
        "PySide6/doc/index.rst": b"doc",
        "PySide6/lib/cmake/PySide6/PySide6Config.cmake": b"cmake",
        "PySide6/Qt/lib/libQt6Core.so": b"runtime",
        "shiboken6/include/shiboken.h": b"header",
        "shiboken6/lib/cmake/Shiboken6/Shiboken6Config.cmake": b"cmake",
        "shiboken6/libshiboken6.abi3.so": b"runtime",
    }
    for name, payload in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)

    policy = TrimPolicy.from_config({})
    trim_tree(root, policy.site_packages, policy.site_packages_keep)

    assert (root / "pkg" / "__init__.py").exists()
    assert not (root / "pkg" / "module.pyi").exists()
    assert (root / "pkg-1.0.dist-info" / "METADATA").exists()
    assert (root / "pkg-1.0.egg-info" / "PKG-INFO").exists()
    assert not (root / "PySide6" / "Qt" / "include").exists()
    assert not (root / "PySide6" / "Qt" / "examples").exists()
    assert not (root / "PySide6" / "scripts").exists()
    assert not (root / "PySide6" / "support").exists()
    assert not (root / "PySide6" / "doc").exists()
    assert not (root / "PySide6" / "lib").exists()
    assert (root / "PySide6" / "Qt" / "lib" / "libQt6Core.so").exists()
    assert not (root / "shiboken6" / "include").exists()
    assert not (root / "shiboken6" / "lib").exists()
    assert (root / "shiboken6" / "libshiboken6.abi3.so").exists()


@pytest.mark.parametrize("preset", ["release", "minimal"])
def test_keep_protects_distribution_metadata_from_explicit_trim(tmp_path, preset):
    """验证显式保留规则可保护发行元数据免于删除。"""
    root = tmp_path / "site-packages"
    metadata = root / "pkg-1.0.dist-info" / "METADATA"
    metadata.parent.mkdir(parents=True)
    metadata.write_bytes(b"metadata")
    module = root / "pkg" / "__init__.py"
    module.parent.mkdir(parents=True)
    module.write_bytes(b"")

    policy = TrimPolicy.from_config({
        "preset": preset,
        "site_packages_keep": ["pkg-1.0.dist-info/**"],
    })
    trim_tree(root, policy.site_packages, policy.site_packages_keep)

    assert metadata.exists()
    assert module.exists()


def test_runtime_optimizer_applies_the_runtime_patterns(tmp_path, monkeypatch):
    """验证运行时优化应用对应规则并返回准确删除统计。"""
    from builder import runtime as runtime_module

    monkeypatch.setattr(runtime_module, "optimize_config", lambda: {})
    root = tmp_path / "runtime"
    for name in (
        "lib/python3.8/tkinter/__init__.py",
        "lib/python3.8/tkinter/tcl/init.tcl",
        "lib/python3.8/lib-dynload/_tkinter.so",
        "lib/python3.8/site-packages/pkg/tests/test_pkg.py",
    ):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"payload")

    result = runtime_module.optimize_runtime_tree(
        root,
        TrimPolicy(runtime=["**/tkinter", "**/tests"]),
    )

    assert not (root / "lib" / "python3.8" / "tkinter").exists()
    assert not (root / "lib" / "python3.8" / "site-packages" / "pkg" / "tests").exists()
    # Only the named trees go: the tkinter extension is a separate path.
    assert (root / "lib" / "python3.8" / "lib-dynload" / "_tkinter.so").exists()
    assert result["removed_files"] == 3
    assert result["removed_dirs"] == 3


def test_site_optimizer_applies_the_site_patterns(tmp_path, monkeypatch):
    """验证应用依赖目录使用 site-packages 专用裁剪规则。"""
    from builder import wheels

    monkeypatch.setattr(wheels, "optimize_config", lambda: {"remove_python_caches": False})
    site = tmp_path / "site-packages"
    (site / "PySide2" / "examples").mkdir(parents=True)
    (site / "PySide2" / "examples" / "demo.py").write_text("", encoding="utf-8")
    (site / "PySide2" / "__init__.py").write_text("", encoding="utf-8")

    result = wheels.optimize_site(
        site,
        trim=TrimPolicy(site_packages=["PySide2/examples"]),
    )

    assert not (site / "PySide2" / "examples").exists()
    assert (site / "PySide2" / "__init__.py").exists()
    assert result["removed_files"] == 1
    assert result["removed_dirs"] == 1


def test_release_preset_explicitly_removes_distribution_metadata():
    """验证 release 预设显式移除包元数据，区别于安全默认值。"""
    policy = TrimPolicy.from_config({"preset": "release"})
    safe = TrimPolicy.from_config({"preset": "safe"})

    assert policy != safe
    assert "**/*.dist-info" in policy.site_packages
    assert "**/*.egg-info" in policy.site_packages


@pytest.mark.parametrize("metadata_kind", ["dist-info", "egg-info"])
@pytest.mark.parametrize("config", [
    {},
    {"preset": "safe"},
    {"preset": "release", "site_packages_keep": ["trim_metadata_demo-1.2.3.*-info/**"]},
    {"preset": "minimal", "site_packages_keep": ["trim_metadata_demo-1.2.3.*-info/**"]},
])
def test_trim_preserves_runtime_version_and_plugin_discovery(tmp_path, monkeypatch, metadata_kind, config):
    """验证安全裁剪后版本查询和插件入口点发现仍可使用。

    Installed metadata is runtime input even when no module imports it."""
    try:
        from importlib import metadata
    except ImportError:
        import importlib_metadata as metadata

    site = tmp_path / "site-packages"
    distribution = site / ("trim_metadata_demo-1.2.3." + metadata_kind)
    distribution.mkdir(parents=True)
    metadata_file = "METADATA" if metadata_kind == "dist-info" else "PKG-INFO"
    (distribution / metadata_file).write_text(
        "Metadata-Version: 2.1\nName: trim-metadata-demo\nVersion: 1.2.3\n",
        encoding="utf-8",
    )
    (distribution / "entry_points.txt").write_text(
        "[builder.tests.plugins]\njson_probe = json:loads\n", encoding="utf-8"
    )
    policy = TrimPolicy.from_config(config)

    trim_tree(site, policy.site_packages, policy.site_packages_keep)

    discovered = list(metadata.Distribution.discover(path=[str(site)]))
    assert len(discovered) == 1
    assert discovered[0].version == "1.2.3"
    monkeypatch.syspath_prepend(str(site))
    assert metadata.version("trim-metadata-demo") == "1.2.3"
    (entry,) = discovered[0].entry_points
    assert entry.group == "builder.tests.plugins"
    assert entry.name == "json_probe"
    assert entry.load()('{"result": 42}') == {"result": 42}


@pytest.mark.parametrize("preset", ["release", "minimal"])
def test_explicit_metadata_trim_removes_both_installed_formats(tmp_path, preset):
    """验证显式元数据裁剪同时处理 dist-info 和 egg-info。"""
    try:
        from importlib import metadata
    except ImportError:
        import importlib_metadata as metadata

    site = tmp_path / "site-packages"
    for suffix, name in (("dist-info", "METADATA"), ("egg-info", "PKG-INFO")):
        distribution = site / ("trim_metadata_demo-1.2.3." + suffix)
        distribution.mkdir(parents=True)
        (distribution / name).write_text(
            "Metadata-Version: 2.1\nName: trim-metadata-demo\nVersion: 1.2.3\n",
            encoding="utf-8",
        )
    policy = TrimPolicy.from_config({"preset": preset})

    trim_tree(site, policy.site_packages, policy.site_packages_keep)

    assert list(metadata.Distribution.discover(path=[str(site)])) == []
    assert not list(site.iterdir())


def test_minimal_preset_adds_the_optional_payload_rules():
    """验证 minimal 预设包含可选图形资源、元数据和 Tcl/Tk 删除规则。"""
    policy = TrimPolicy.from_config({"preset": "minimal"})

    assert "PySide*/**/opengl32sw.dll" in policy.site_packages
    assert "PyQt*/**/opengl32sw.dll" in policy.site_packages
    assert "PySide*/**/plugins/platforms/*qdirect2d*" in policy.site_packages
    assert "PyQt*/**/plugins/platforms/*qminimal*" in policy.site_packages
    assert "PySide*/**/translations/*.qm" in policy.site_packages
    assert "PyQt*/**/translations/*.qm" in policy.site_packages
    assert "PySide*/**/plugins/imageformats/*qwebp*" in policy.site_packages
    assert "PyQt*/**/plugins/imageformats/*qtiff*" in policy.site_packages
    assert "**/*.dist-info" in policy.site_packages
    assert "**/*.egg-info" in policy.site_packages
    assert "**/tkinter" in policy.runtime
    assert "**/tcl[0-9]*" in policy.runtime
    assert policy.has_site_rules and policy.has_runtime_rules


def test_minimal_preset_matches_every_supported_qt_layout(tmp_path):
    """验证 minimal 规则覆盖各 Qt 布局且保留必需运行资源。

    The same preset has to prune flat PySide and nested PySide/PyQt wheels.

    The 0.17.14 patterns started with a single ``*``: they matched
    ``PySide2/plugins/...`` on Windows but not ``PySide6/Qt/plugins/...`` or
    ``PyQt6/Qt6/plugins/...``, so the preset was a no-op on macOS, Linux and
    PyQt on every platform.
    """
    policy = TrimPolicy.from_config({"preset": "minimal"})
    root = tmp_path / "site-packages"
    removed = {
        # PySide2 on Windows: payload beside the package.
        "PySide2/opengl32sw.dll",
        "PySide2/plugins/platforms/qdirect2d.dll",
        "PySide2/plugins/platforms/qminimal.dll",
        "PySide2/translations/qtbase_zh_CN.qm",
        "PySide2/plugins/imageformats/qwebp.dll",
        "PySide2/plugins/imageformats/qtiff.dll",
        "PySide2/examples/demo.py",
        "PySide2/include/QtCore/qobject.h",
        # PySide6 on macOS/Linux: everything under Qt/.
        "PySide6/Qt/plugins/platforms/libqminimal.dylib",
        "PySide6/Qt/translations/qtbase_zh_CN.qm",
        "PySide6/Qt/translations/qt_en.qm",
        "PySide6/Qt/plugins/imageformats/libqwebp.dylib",
        "PySide6/Qt/plugins/imageformats/libqtiff.dylib",
        "PySide6/Qt/examples/demo.py",
        "PySide6/Qt/include/QtCore/qobject.h",
        # PyQt6: everything under Qt6/.
        "PyQt6/Qt6/plugins/platforms/qminimal.dll",
        "PyQt6/Qt6/translations/qtbase_zh_CN.qm",
        "PyQt6/Qt6/plugins/imageformats/qwebp.dll",
        "PyQt6/Qt6/plugins/imageformats/qtiff.dll",
        "PyQt6/Qt6/examples/demo.py",
        "PyQt6/Qt6/include/QtCore/qobject.h",
        # PyQt5: everything under Qt5/.
        "PyQt5/Qt5/plugins/platforms/libqminimal.so",
        "PyQt5/Qt5/translations/qtbase_zh_CN.qm",
        "PyQt5/Qt5/plugins/imageformats/libqwebp.so",
    }
    kept = {
        # The desktop platform plugin is what makes the window appear.
        "PySide2/plugins/platforms/qwindows.dll",
        "PySide6/Qt/plugins/platforms/libqcocoa.dylib",
        "PyQt6/Qt6/plugins/platforms/qwindows.dll",
        "PyQt5/Qt5/plugins/platforms/libqxcb.so",
        # Formats the preset does not name.
        "PySide2/plugins/imageformats/qgif.dll",
        "PySide6/Qt/plugins/imageformats/libqgif.dylib",
    }
    for name in removed | kept:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"payload")

    trim_tree(root, policy.site_packages)

    missing = sorted(name for name in removed if (root / name).exists())
    assert not missing, f"minimal left layout-specific payload behind: {missing}"
    lost = sorted(name for name in kept if not (root / name).exists())
    assert not lost, f"minimal removed payload it must keep: {lost}"


def test_minimal_runtime_rules_match_the_versioned_tcl_and_tk_trees(tmp_path):
    """验证 minimal 规则识别带版本号的 Tcl/Tk 目录。

    Tcl/Tk directories are versioned, so ``**/tcl`` alone removed nothing."""
    policy = TrimPolicy.from_config({"preset": "minimal"})
    root = tmp_path / "runtime"
    removed = {
        "include/python3.13/Python.h",
        "lib/pkgconfig/python-3.13.pc",
        "lib/tcl8.6/init.tcl",
        "lib/tk8.6/tk.tcl",
        "lib/itcl4.2.4/itcl.tcl",
        "lib/thread2.8.9/thread.tcl",
    }
    kept = {
        "lib/python3.13/os.py",
        "lib/python3.13/threading.py",
        "lib/libpython3.13.dylib",
    }
    for name in removed | kept:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"payload")

    trim_tree(root, policy.runtime)

    missing = sorted(name for name in removed if (root / name).exists())
    assert not missing, f"minimal left runtime development payload behind: {missing}"
    lost = sorted(name for name in kept if not (root / name).exists())
    assert not lost, f"minimal removed runtime payload it must keep: {lost}"


def test_preset_patterns_are_deduplicated_against_the_configured_ones():
    """验证预设与用户配置的相同模式只保留一次。"""
    policy = TrimPolicy.from_config({
        "preset": "minimal",
        "site_packages": ["**/*.pyi", "PySide2/examples"],
        "runtime": ["**/tkinter"],
    })

    assert policy.site_packages.count("**/*.pyi") == 1
    assert policy.site_packages.count("PySide2/examples") == 1
    assert policy.runtime.count("**/tkinter") == 1


def test_a_command_line_preset_overrides_the_configured_one():
    """验证命令行预设覆盖文件配置而不叠加旧预设内容。"""
    policy = TrimPolicy.from_config({"preset": "minimal"}, preset="safe")

    assert "*/opengl32sw.dll" not in policy.site_packages
    assert "**/tkinter" not in policy.runtime
    # The safe override retains metadata and removes minimal's optional rules.
    assert "**/*.dist-info" not in policy.site_packages
    assert "**/*.egg-info" not in policy.site_packages
    assert "**/idlelib" in policy.runtime


def test_an_unknown_preset_is_rejected():
    """验证未知裁剪预设在执行前被拒绝。"""
    with pytest.raises(RuntimeError, match="preset"):
        TrimPolicy.from_config({"preset": "tiny"})


def test_template_declares_the_trim_interface():
    """验证配置模板列出完整裁剪接口并使用安全默认值。"""
    from builder.compat import tomllib
    from builder.config import app_template_path
    from builder.trim import GLOBAL_RUNTIME, GLOBAL_SITE_PACKAGES

    data = tomllib.loads(app_template_path().read_text(encoding="utf-8"))
    trim = data["tool"]["builder"]["trim"]
    assert trim["preset"] == "safe"
    # Universal payload lives in the code, not in every project's config.
    assert trim["site_packages"] == []
    assert trim["runtime"] == []
    assert "**/*.dist-info" not in GLOBAL_SITE_PACKAGES
    assert "**/*.egg-info" not in GLOBAL_SITE_PACKAGES
    assert "**/*.pyi" in GLOBAL_SITE_PACKAGES
    assert "PySide*/**/examples" in GLOBAL_SITE_PACKAGES
    assert "PyQt*/**/include" in GLOBAL_SITE_PACKAGES
    assert "PySide*/scripts" in GLOBAL_SITE_PACKAGES
    assert "PySide*/lib" in GLOBAL_SITE_PACKAGES
    assert "shiboken*/lib" in GLOBAL_SITE_PACKAGES
    assert "**/idlelib" in GLOBAL_RUNTIME
    assert "**/tests" in GLOBAL_RUNTIME
    assert trim["site_packages_keep"] == []
    assert trim["runtime_keep"] == []


def test_the_cli_exposes_repeatable_trim_options(capsys):
    """验证命令行公开可重复传入的裁剪和保留选项。"""
    import build

    with pytest.raises(SystemExit) as exit_info:
        build.main(["--help"])

    assert exit_info.value.code == 0
    help_text = capsys.readouterr().out
    for option in (
        "--trim-preset",
        "--trim-site",
        "--trim-site-keep",
        "--trim-runtime",
        "--trim-runtime-keep",
    ):
        assert option in help_text
