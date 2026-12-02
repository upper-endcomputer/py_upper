#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_cython_dependencies.py
@时间    :2026/11/28 22:29:37
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证外部声明变更与增量输出一致性。
'''

import os
from pathlib import Path
import sys

import pytest

from builder import application_build as pb


def test_external_include_changes_generated_code(tmp_path, monkeypatch):
    """用实际 Cython 验证外部 include 内容改变使缓存失效且增量结果等于全量生成。"""
    cython = pytest.importorskip('Cython')
    if not pb._supported_cython(cython.__version__):
        pytest.skip('requires a supported Cython version')
    app = tmp_path / 'app'
    src = app / 'src/demo.py'
    src.parent.mkdir(parents=True)
    src.write_text('def f(x):\n    return x + 1\n')
    src.with_suffix('.pxd').write_text('include "../../external declaration.pxi"\n')
    declaration = tmp_path / 'external declaration.pxi'
    declaration.write_text('cpdef int f(int x)\n')
    monkeypatch.setattr(pb, "app_dir", lambda: app)
    monkeypatch.setattr(pb, "build_dir", lambda: tmp_path / 'build')
    monkeypatch.setattr(pb, '_cython_env', lambda _: os.environ.copy())
    monkeypatch.setattr(pb, 'incremental_build_enabled', lambda: True)
    output = pb.cythonize_to_c([src], Path(sys.executable))[src]
    before = output.read_bytes()
    stamp = output.stat().st_mtime_ns
    pb.cythonize_to_c([src], Path(sys.executable))
    assert output.stat().st_mtime_ns == stamp
    unrelated = src.parent / 'unrelated.pxd'
    unrelated.write_text('ctypedef int unused\n')
    pb.cythonize_to_c([src], Path(sys.executable))
    stamp = output.stat().st_mtime_ns
    unrelated.write_text('ctypedef double unused\n')
    pb.cythonize_to_c([src], Path(sys.executable))
    assert output.stat().st_mtime_ns == stamp
    declaration.write_text('cpdef double f(double x)\n')
    pb.cythonize_to_c([src], Path(sys.executable))
    incremental = output.read_bytes()
    assert incremental != before
    monkeypatch.setattr(pb, 'incremental_build_enabled', lambda: False)
    pb.cythonize_to_c([src], Path(sys.executable))
    assert output.read_bytes() == incremental


def test_cython_probe_reports_absence_without_raising(monkeypatch):
    """宿主没有 Cython 时探测返回 None，且不产生 ModuleNotFoundError 或 SystemExit。"""
    calls = []

    class Probe:
        returncode = 0
        stdout = '\n'

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return Probe()

    monkeypatch.setattr(pb.subprocess, 'run', fake_run)
    assert pb._cython_version(Path(sys.executable), {}) is None
    command, kwargs = calls[0]
    program = command[-1]
    assert 'find_spec' in program
    assert 'import Cython;' not in program
    assert 'sys.exit(' not in program and 'exit(' not in program
    assert kwargs.get('check') is False
