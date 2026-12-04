#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_config.py
@时间    :2026/09/30 14:13:39
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证应用配置默认值与校验。
'''

import sys
from pathlib import Path

import pytest

from builder.config import TARGETS, runtime_spec

def test_targets_and_abi():
    """验证目标平台三元组和运行时 ABI 标记。"""
    assert TARGETS["windows-x86"].triple == "i686-pc-windows-msvc"
    assert runtime_spec(TARGETS["linux-x86_64"]).abi_tag.startswith("cp")

def test_development_python_is_independent(monkeypatch):
    """验证开发解释器不依赖目标平台运行时路径。"""
    monkeypatch.setenv("BUILDER_PYTHON", sys.executable)
    from builder.config import require_local_python
    assert require_local_python().resolve() == Path(sys.executable).resolve()

def test_all_release_targets_are_declared():
    """验证七个受支持发布目标均有配置且没有意外增减。"""
    assert set(TARGETS) == {
        "windows-x86", "windows-x86_64", "windows-arm64",
        "macos-x86_64", "macos-arm64",
        "linux-x86_64", "linux-arm64",
    }


def test_project_version_and_user_agent():
    """验证下载客户端标识使用项目声明的版本号。"""
    from builder.config import load_app_config, project_version, user_agent
    assert project_version() == load_app_config()["project"]["version"]
    assert user_agent() == f"builder/{project_version()}"


def test_app_name_is_configurable(monkeypatch):
    """验证产品名称与标识符均可通过配置覆盖。"""
    import builder.config as config
    monkeypatch.setattr(config, "load_app_config", lambda: {
        "project": {"version": "0.16.3"},
        "tool": {"builder": {"app": {"name": "Demo Tool", "identifier": "com.example.demo"}}},
    })
    assert config.app_name() == "Demo Tool"
    assert config.app_identifier() == "com.example.demo"


def test_target_extension_suffix_matches_cpython_importer_conventions():
    """验证各平台扩展后缀与 CPython 的导入命名一致。"""
    from builder.config import TARGETS, target_extension_suffix

    assert target_extension_suffix(TARGETS["windows-x86_64"], "3.13", "cp313") == ".cp313-win_amd64.pyd"
    assert target_extension_suffix(TARGETS["linux-x86_64"], "3.13", "cp313") == ".cpython-313-x86_64-linux-gnu.so"
    assert target_extension_suffix(TARGETS["linux-arm64"], "3.13", "cp313") == ".cpython-313-aarch64-linux-gnu.so"
    assert target_extension_suffix(TARGETS["macos-arm64"], "3.13", "cp313") == ".cpython-313-darwin.so"
    assert target_extension_suffix(TARGETS["macos-x86_64"], "3.13", "cp313") == ".cpython-313-darwin.so"


@pytest.mark.parametrize("value", ["all", "directory", "none"])
def test_cython_merge_mode_accepts_declared_values(monkeypatch, value):
    """验证 Cython 合并模式配置被原样解析。"""
    from builder import config

    monkeypatch.setattr(config, "cython_config", lambda: {"merge": value})
    assert config.cython_merge_mode() == value


@pytest.mark.parametrize("value", [True, False, "dir", "package", "on", "off", "true", "false", "yes", "no", "0", "1", "", 0, 1, None, "ALL"])
def test_cython_merge_mode_rejects_values_outside_the_contract(monkeypatch, value):
    """拒绝隐式别名与布尔/数字值，配置只接受三个公开模式。"""
    from builder import config
    monkeypatch.setattr(config, "cython_config", lambda: {"merge": value})
    with pytest.raises(RuntimeError, match="merge must be one of"):
        config.cython_merge_mode()


def test_cython_merge_mode_defaults_to_none(monkeypatch):
    """未配置合并时保持逐模块编译。"""
    from builder import config
    monkeypatch.setattr(config, "cython_config", lambda: {})
    assert config.cython_merge_mode() == "none"


@pytest.mark.parametrize(('version', 'tag'), [('3.8.10', 'cp38'), ('3.9.13', 'cp39'), ('3.13.5', 'cp313')])
def test_python_tag_omits_the_patch_version(monkeypatch, version, tag):
    """wheel 的 Python 标签只包含主次版本，补丁号不能泄漏进 ABI 标签。"""
    from builder import config
    monkeypatch.setattr(config, 'python_version', lambda: version)
    assert runtime_spec(TARGETS['windows-x86_64']).abi_tag == tag


def test_import_library_search_skips_stable_abi_only_directory(tmp_path):
    """优先目录仅有稳定 ABI 库时，仍须找到后续目录中的目标版本库。"""
    from types import SimpleNamespace
    from builder.toolchain import windows_import_library
    (tmp_path / 'libs').mkdir()
    (tmp_path / 'libs/python3.lib').touch()
    (tmp_path / 'install/libs').mkdir(parents=True)
    (tmp_path / 'install/libs/python313.lib').touch()
    target = SimpleNamespace(sdk_root=tmp_path, include_dir=tmp_path / 'include', python_major_minor='3.13')
    assert windows_import_library(target) == (target.include_dir, tmp_path / 'install/libs', 'python313')


@pytest.mark.parametrize("content", ["", "tool = 42", "[tool]\nbuilder = true", "[tool.other]\nname = 'unrelated'"])
def test_builder_requires_its_own_configuration_table(tmp_path, monkeypatch, content):
    """构建表缺失或类型错误时直接失败，不转为空配置或读取其他工具的表。"""
    import builder.config as config
    path = tmp_path / "pyproject.toml"
    path.write_text(content, encoding="utf-8")
    with config.use_context(config.BuildContext(tmp_path, tmp_path / "build")), pytest.raises(RuntimeError, match=r"\[tool\.builder\] must be a table"):
        config.builder_config()


def test_builder_table_is_independent_of_other_tools(tmp_path, monkeypatch):
    """配置文件可包含其他工具的表，但构建器只读取自己的表。"""
    import builder.config as config
    path = tmp_path / "pyproject.toml"
    path.write_text(
        "[tool.builder.runtime]\npython = '3.13.5'\n\n[tool.other.runtime]\npython = '3.7.17'\n",
        encoding="utf-8",
    )
    with config.use_context(config.BuildContext(tmp_path, tmp_path / "build")):
        assert config.builder_config()["runtime"]["python"] == "3.13.5"


@pytest.mark.parametrize('selection', ['explicit', 'app', 'current', 'path'])
def test_development_python_preserves_virtual_environment(tmp_path, monkeypatch, selection):
    """开发解释器必须保留虚拟环境入口，子进程才能找到该环境安装的依赖。"""
    import os
    import subprocess
    import venv
    from builder import config

    app = tmp_path / 'app'
    environment = app / '.venv'
    venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(environment)
    executable = environment / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    monkeypatch.delenv('BUILDER_PYTHON', raising=False)
    monkeypatch.setattr(config, 'app_dir', lambda: app if selection == 'app' else tmp_path / 'other')
    if selection == 'explicit':
        monkeypatch.setenv('BUILDER_PYTHON', str(executable))
    elif selection == 'current':
        monkeypatch.setattr(sys, 'executable', str(executable))
    elif selection == 'path':
        monkeypatch.setattr(sys, 'executable', str(tmp_path / 'missing'))
        monkeypatch.setattr(config.shutil, 'which', lambda name: str(executable))
    selected = config.require_local_python()
    prefix = subprocess.check_output([str(selected), '-c', 'import sys; print(sys.prefix)'], text=True).strip()
    assert Path(prefix) == environment


@pytest.mark.parametrize("fragment", [
    'cython="invalid"', 'native=42', 'dependencies=false',
    '[tool.builder.build]\njobs=1.9', '[tool.builder.build]\nincremental="false"',
    '[tool.builder.native]\nexclude=[42]', '[tool.builder.egg]\nenabled="false"',
    '[tool.builder.build]\njob=4',
])
def test_configuration_boundary_rejects_invalid_input(tmp_path, fragment):
    """错误表、类型和拼写在首次读取时失败，不能变为默认配置。"""
    from builder.config import BuildContext, use_context, load_app_config
    (tmp_path / "pyproject.toml").write_text('[tool.builder]\n' + fragment)
    with use_context(BuildContext(tmp_path, tmp_path / "build")):
        with pytest.raises(RuntimeError):
            load_app_config()


def test_working_trees_isolate_apps_and_python_versions(tmp_path):
    """同一缓存根下不同应用或运行时不得覆盖 wheel 与 staging。"""
    from builder.config import BuildContext, use_context, work_dir
    paths = []
    for name, version in [('a', '3.11.9'), ('b', '3.11.9'), ('a', '3.13.5')]:
        application = tmp_path / name
        application.mkdir(exist_ok=True)
        (application / 'pyproject.toml').write_text('[tool.builder.runtime]\npython="' + version + '"')
        with use_context(BuildContext(application, tmp_path / 'build')):
            paths.append(work_dir())
    assert len(set(paths)) == 3
