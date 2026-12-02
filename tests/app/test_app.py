#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_app.py
@时间    :2026/09/30 14:12:55
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证模板入口、名称与资源路径。应用独立于构建工具。
'''

from __future__ import annotations

from pathlib import Path

import pytest

def test_application_returns_gui_exit_code(monkeypatch, capsys):
    """入口透传事件循环退出码，不执行演示业务或输出文案。"""
    import application
    monkeypatch.setattr(application, "run_gui", lambda: 7)
    assert application.main() == 7
    assert capsys.readouterr().out == ""


def test_resource_root_prefers_the_launcher_exported_home(monkeypatch, tmp_path):
    """验证资源目录优先采用启动器导出的应用目录，开发态回到源码资源目录。

    The launcher knows the bundle root; counting parent directories guesses."""
    from utils import paths

    monkeypatch.delenv(paths.BUNDLE_HOME_ENV, raising=False)
    assert paths.bundle_home() is None
    assert paths.resource_root() == Path(paths.__file__).resolve().parents[2] / "resources"

    monkeypatch.setenv(paths.BUNDLE_HOME_ENV, str(tmp_path))
    assert paths.bundle_home() == tmp_path.resolve()
    assert paths.resource_root() == tmp_path.resolve() / "resources"


def test_paths_survive_the_builtin_file_a_merged_bundle_reports(monkeypatch, tmp_path):
    """验证合并扩展的内建模块路径不会被误当成源码路径。

    A merged bundle is a built-in module: __file__ is "built-in", not a path."""
    from utils import paths

    monkeypatch.delenv(paths.BUNDLE_HOME_ENV, raising=False)
    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)
    monkeypatch.setattr(paths, "__file__", "built-in")
    monkeypatch.setattr(paths.sys, "executable", str(tmp_path / "Upper.exe"))

    assert paths._module_file() is None
    assert paths._project_root() is None
    assert paths._declared_app_name() is None
    assert paths.app_name() == paths._DEFAULT_APP_NAME
    assert paths.resource_root() == tmp_path.resolve() / "resources"


def test_declared_app_name_ignores_the_project_section(tmp_path, monkeypatch):
    """验证产品名称读取专用配置，而不误用发行包名称。"""
    from utils import paths

    project = tmp_path / "app" / "pyproject.toml"
    project.parent.mkdir(parents=True)
    project.write_text(
        '[project]\nname = "not-the-app-name"\n\n[tool.builder.app]\nname = "Real App"  # inline comment\n',
        encoding="utf-8",
    )
    module = project.parent / "src" / "utils" / "paths.py"
    module.parent.mkdir(parents=True)
    module.write_text("", encoding="utf-8")
    monkeypatch.setattr(paths, "__file__", str(module))

    assert paths._declared_app_name() == "Real App"


def test_gui_opens_a_window_headlessly(monkeypatch, capsys):
    """运行无显示 GUI 入口，验证窗口初始化成功并正常退出。

    The Qt window is the real check that a bundled PySide6 payload works.

    The development interpreter may not have PySide6 installed, so this is
    skipped there; the packaged application exercises the same code path in the
    build's launcher smoke and in the CI integration run.
    """
    pytest.importorskip("PySide6.QtWidgets", reason="PySide6 is only required for the packaged application")

    from application import run_gui

    monkeypatch.setenv("BUILDER_HEADLESS", "1")
    monkeypatch.delenv("QT_QPA_PLATFORM", raising=False)

    assert run_gui() == 0
    assert "GUI OK offscreen" in capsys.readouterr().out


def test_source_name_uses_owned_template_without_local_config(tmp_path, monkeypatch):
    """A fresh copy reads its own tracked identity before build configuration exists."""
    from utils import paths

    (tmp_path / "pyproject.toml.example").write_text(
        '[tool.builder.app]\nname = "Copied App"\n', encoding="utf-8"
    )
    monkeypatch.setattr(paths, "_project_root", lambda: tmp_path)
    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)
    assert paths.app_name() == "Copied App"
    (tmp_path / "pyproject.toml").write_text(
        '[tool.builder.app]\nname = "Local App"\n', encoding="utf-8"
    )
    assert paths.app_name() == "Local App"


def test_application_imports_without_base_modules(tmp_path):
    """Copy only app: entry import and configuration must not require tools or Qt."""
    import os
    import shutil
    import subprocess
    import sys

    source = Path(__file__).resolve().parents[2] / "app"
    copied = tmp_path / "standalone"
    shutil.copytree(source / "src", copied / "src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(source / "pyproject.toml.example", copied / "pyproject.toml.example")
    result = subprocess.run(
        [sys.executable, "-I", "-c", "import sys; sys.path.insert(0, 'src'); import application; from utils.paths import app_name; assert callable(application.main); assert app_name(); assert not any(n.startswith(('builder', 'PySide', 'PyQt')) for n in sys.modules)"],
        cwd=copied, env=dict(os.environ, PYTHONPATH=""), capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize('content,expected', [
    ('[tool.builder.app] # title\nname = "Custom"\n', 'Custom'),
    ('[tool.builder.app]\nname = "\\u4e0a\\u4f4d\\u673a"\n', '上位机'),
    ('[tool.builder.app]\nname = "A \\"quoted\\" App"\n', 'A "quoted" App'),
    ('tool.builder.app.name = "Dotted"\n', 'Dotted'),
    ('[tool.builder.app]\nname = """Multi-line syntax"""\n', 'Multi-line syntax'),
])
def test_source_name_uses_toml_semantics(tmp_path, monkeypatch, content, expected):
    """合法 TOML 的注释、转义和键形式不能改变名称语义。"""
    from utils import paths
    (tmp_path / 'pyproject.toml').write_text(content, encoding='utf-8')
    monkeypatch.setattr(paths, '_project_root', lambda: tmp_path)
    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)
    assert paths.app_name() == expected


@pytest.mark.parametrize('content', [
    '[tool.builder.app]\nname = "unfinished',
    '[tool.builder.app]\nname = ""',
    '[tool.builder.app]\nname = "../other"',
    '[tool.builder.app]\nname = 42',
])
def test_source_name_rejects_invalid_configuration(tmp_path, monkeypatch, content):
    """存在但无效的本机配置不能静默回退到模板名称。"""
    from utils import paths
    (tmp_path / 'pyproject.toml').write_text(content, encoding='utf-8')
    monkeypatch.setattr(paths, '_project_root', lambda: tmp_path)
    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)
    with pytest.raises(ValueError):
        paths.app_name()
