#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_doctor.py
@时间    :2026/10/07 19:09:05
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证构建环境诊断。
'''

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_build_cli():
    """按文件路径加载构建 CLI，隔离命令行执行入口。

    Load tools/build.py without running its ``main()``."""
    spec = importlib.util.spec_from_file_location("builder_build_cli", ROOT / "tools" / "build.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_doctor_fails_when_a_build_tool_is_missing(monkeypatch, capsys):
    """验证缺少 CMake 或 Ninja 时诊断失败并列出缺失项。

    The diagnostic doubles as the CI toolchain gate, so a missing tool must exit non-zero."""
    from builder.config import TARGETS

    build = _load_build_cli()
    monkeypatch.setattr(build, "shutil", type("S", (), {"which": staticmethod(lambda name: None)}))
    monkeypatch.setattr(build, "describe_toolchain", lambda target: {"target": target.key})

    assert build._doctor(TARGETS["linux-x86_64"]) == 1
    assert "doctor: FAILED, missing: cmake, ninja" in capsys.readouterr().out


def test_doctor_passes_when_the_toolchain_resolves(monkeypatch, capsys):
    """验证依赖工具与目标编译器均可解析时诊断成功。"""
    from builder.config import TARGETS

    build = _load_build_cli()
    monkeypatch.setattr(
        build, "shutil", type("S", (), {"which": staticmethod(lambda name: "/usr/bin/" + name)})
    )
    monkeypatch.setattr(build, "describe_toolchain", lambda target: {"target": target.key, "compiler": "/usr/bin/cc"})

    assert build._doctor(TARGETS["linux-x86_64"]) == 0
    assert "doctor: FAILED" not in capsys.readouterr().out


def test_doctor_reports_an_unresolvable_toolchain_as_missing(monkeypatch, capsys):
    """验证目标编译器解析失败被归入缺失工具而非未捕获异常。"""
    from builder.config import TARGETS

    build = _load_build_cli()
    monkeypatch.setattr(
        build, "shutil", type("S", (), {"which": staticmethod(lambda name: "/usr/bin/" + name)})
    )

    def unavailable(target):
        """模拟目标编译器不可用并保留具体诊断原因。"""
        raise RuntimeError("no compiler for this target")

    monkeypatch.setattr(build, "describe_toolchain", unavailable)

    assert build._doctor(TARGETS["linux-x86_64"]) == 1
    out = capsys.readouterr().out
    assert "toolchain: UNAVAILABLE: no compiler for this target" in out
    assert "doctor: FAILED, missing: toolchain" in out


def test_doctor_fails_without_development_python(monkeypatch, capsys):
    """开发解释器不可用必须让诊断返回失败。"""
    from builder.config import host_target
    build = _load_build_cli()
    def unavailable():
        raise RuntimeError('no development Python')
    monkeypatch.setattr(build, 'require_local_python', unavailable)
    monkeypatch.setattr(build.shutil, 'which', lambda name: '/tools/' + name)
    monkeypatch.setattr(build, 'describe_toolchain', lambda target: {})
    assert build._doctor(host_target()) == 1
    assert 'doctor: FAILED, missing: dev-python' in capsys.readouterr().out
