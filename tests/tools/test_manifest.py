#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_manifest.py
@时间    :2026/09/30 14:13:39
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证清单摘要和文件覆盖。
'''

import json

from builder.config import RuntimeSpec, TARGETS
from builder.manifest import build_manifest, canonical_json, manifest_hash, validate_manifest


def test_manifest_round_trip_is_portable_and_hashed(tmp_path):
    """验证运行时清单使用相对路径且可生成有效摘要。"""
    target = TARGETS["linux-x86_64"]
    runtime = tmp_path / "runtime"; sdk = tmp_path / "sdk"
    runtime.mkdir(); (sdk / "bin").mkdir(parents=True); (sdk / "include").mkdir()
    (sdk / "bin" / "python3.13").write_text("", encoding="utf-8")
    (sdk / "include" / "Python.h").write_text("", encoding="utf-8")
    spec = RuntimeSpec("local", "3.13.5", target, runtime, sdk, target.wheel_platforms(("manylinux_2_17",)))
    data = build_manifest(spec, {"python":"3.13.5","python_tag":"cp313","python_platform_tag":"manylinux_2_17_x86_64","python_executable":sdk/"bin/python3.13","include_dir":sdk/"include"})
    validate_manifest(data, target, spec)
    assert data["python_executable"] == "bin/python3.13"
    assert str(tmp_path) not in canonical_json(data).decode()
    assert len(manifest_hash(data)) == 64


def test_manifest_hash_is_deterministic():
    """验证 JSON 往返不会改变规范化清单摘要。"""
    data = {"b": 2, "a": 1}
    assert manifest_hash(data) == manifest_hash(json.loads(json.dumps(data)))
