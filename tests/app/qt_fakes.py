#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :qt_fakes.py
@时间    :2026/09/30 14:13:39
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :为应用测试提供可注入的 Qt 替身，用于验证绑定选择和对象装配。
'''

from __future__ import annotations

import sys
import types
QT_BINDINGS = ("PySide6", "PyQt6", "PySide2", "PyQt5")


def install_fake_binding(monkeypatch, bindings: dict[str, dict[str, dict[str, object]]]):
    """隔离注入假 Qt 包并重置 binding 缓存；只验证装配行为，不证明真实 GUI 可运行。

    Install fake Qt packages in sys.modules for one test.

    Every binding the caller did not fake is shadowed with ``None``: importing a
    module set to None raises ImportError, so detection lands on the fake one
    even on a machine that has a real binding installed. The shim's
    process-global cache is reset too, or the fake leaks into later tests.
    """
    from utils import qt_compat

    for name in QT_BINDINGS:
        if name not in bindings:
            monkeypatch.setitem(sys.modules, name, None)
    for name, submodules in bindings.items():
        package = types.ModuleType(name)
        package.__path__ = []
        monkeypatch.setitem(sys.modules, name, package)
        for submodule, members in submodules.items():
            module = types.ModuleType(f"{name}.{submodule}")
            for member, value in members.items():
                setattr(module, member, value)
            monkeypatch.setitem(sys.modules, f"{name}.{submodule}", module)
    monkeypatch.setattr(qt_compat, "_binding", None)
    monkeypatch.setattr(qt_compat, "_modules", {})
    return qt_compat
