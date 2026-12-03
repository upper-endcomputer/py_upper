#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_package.py
@时间    :2026/09/30 14:13:39
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证候选目录组装和发布替换。
'''

import json

from builder.config import TARGETS, project_version
from builder.package import write_release_manifest


def test_release_manifest_is_deterministic_and_hashed(tmp_path):
    """验证发布清单记录目标、版本、相对文件路径及内容摘要。"""
    out = tmp_path / "dist"
    (out / "DemoApp").mkdir(parents=True)
    (out / "DemoApp" / "DemoApp").write_bytes(b"launcher")
    path = write_release_manifest(TARGETS["linux-x86_64"], out)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == project_version()
    assert data["target"] == "linux-x86_64"
    assert data["files"][0]["path"] == "DemoApp/DemoApp"
    assert len(data["files"][0]["sha256"]) == 64


def test_application_copy_preserves_dependency_payloads(tmp_path, monkeypatch):
    """应用清理不得删除第三方源码资源或无源码的字节码模块。"""
    from builder import application_build as build

    app = tmp_path / 'app'
    source = app / 'src'
    source.mkdir(parents=True)
    (source / 'main.py').write_text('value = 1\n')
    (source / 'generated.c').write_text('generated')
    (source / 'dependency').mkdir()
    (source / 'dependency' / 'kernel.c').write_text('application generated')
    (source / '__pycache__').mkdir()
    (source / '__pycache__' / 'main.pyc').write_bytes(b'cache')
    site = tmp_path / 'site'
    dependency = site / 'dependency'
    dependency.mkdir(parents=True)
    payloads = {'kernel.c': b'C source', 'kernel.cpp': b'C++ source', 'module.pyc': b'bytecode'}
    for name, contents in payloads.items():
        (dependency / name).write_bytes(contents)
    monkeypatch.setattr(build, 'app_dir', lambda: app)

    build.copy_python_tree(site)

    assert (site / 'main.py').is_file()
    assert not (site / 'generated.c').exists()
    assert not (site / '__pycache__').exists()
    for name, contents in payloads.items():
        assert (dependency / name).read_bytes() == contents
