#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_startup_benchmark.py
@时间    :2026/12/01 11:48:00
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :启动探针应从产物元数据解析路径，覆盖改名及三个平台。
'''

import importlib.util
import json
from pathlib import Path

import pytest


@pytest.mark.parametrize('target', ['macos-arm64', 'linux-x86_64', 'windows-x64'])
def test_bundle_layout_uses_packaged_version_and_product_name(tmp_path, target):
    """不依赖 Upper 或 Python 3.13，重命名 launcher 可显式指定。"""
    path = Path(__file__).resolve().parents[2] / 'tools/startup_probe.py'
    spec = importlib.util.spec_from_file_location('startup_benchmark', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    mac = target.startswith('macos')
    windows = target.startswith('windows')
    bundle = tmp_path / ('Renamed.app' if mac else 'Renamed')
    home = bundle / 'Contents/Resources' if mac else bundle
    home.mkdir(parents=True)
    (home / 'build-info.json').write_text(json.dumps({'target': target, 'target_python': '3.12.8'}))
    launcher = bundle / 'Contents/MacOS/Renamed' if mac else bundle / ('Renamed.exe' if windows else 'Renamed')
    python = home / 'runtime' / ('python.exe' if windows else 'bin/python3.12')
    for file in (launcher, python):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    assert module.bundle_layout(bundle)[:3] == (home, launcher, python)
    renamed = launcher.with_name('custom-launcher')
    launcher.rename(renamed)
    assert module.bundle_layout(bundle, renamed)[1] == renamed
    python.unlink()
    with pytest.raises(FileNotFoundError):
        module.bundle_layout(bundle, renamed)
