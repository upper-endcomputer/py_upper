#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :build_fixtures.py
@时间    :2026/11/29 22:03:22
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :构建测试共享编译驱动隔离夹具，不执行真实构建。
'''

from pathlib import Path
import pytest
from builder import application_build


@pytest.fixture
def isolated_extension_build(monkeypatch):
    """复用应用路径、转换器与目标 SDK 的桩设置，执行器由每个测试提供。"""
    def setup(app_root, build, source, generated, target_python, toolchain, fake_run):
        monkeypatch.setattr(application_build, "app_dir", lambda: app_root)
        monkeypatch.setattr(application_build, "build_dir", lambda: build)
        monkeypatch.setattr(application_build, "require_local_python", lambda: Path("/fake/python3"))
        monkeypatch.setattr(application_build, "cython_merge_mode", lambda: "none")
        monkeypatch.setattr(application_build, "cythonize_to_c", lambda sources, host: {source: generated})
        monkeypatch.setattr(application_build, "resolve_target_python", lambda value: target_python)
        monkeypatch.setattr(application_build, "resolve_toolchain", lambda value: toolchain)
        monkeypatch.setattr(application_build.subprocess, "run", fake_run)
    return setup
