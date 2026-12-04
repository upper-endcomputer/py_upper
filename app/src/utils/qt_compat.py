#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :qt_compat.py
@时间    :2026/10/15 15:53:17
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :按需加载 PySide6，统一应用 Qt 导入边界并保留原始导入错误。
'''

from __future__ import annotations

import importlib
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6 import QtCore as QtCore, QtGui as QtGui, QtWidgets as QtWidgets


def qt_binding() -> str:
    """返回应用唯一支持的 Qt binding。"""
    importlib.import_module("PySide6")
    return "PySide6"


def qt_major() -> int:
    """返回固定的 Qt 主版本。"""
    return 6


def __getattr__(name: str) -> Any:
    """按需加载 Qt 子模块；损坏安装和缺失依赖的原始异常直接传播。"""
    if name.startswith("Qt"):
        return importlib.import_module("PySide6." + name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def Signal(*args: Any, **kwargs: Any) -> Any:
    """转交 PySide6 信号工厂。"""
    return importlib.import_module("PySide6.QtCore").Signal(*args, **kwargs)


def Slot(*args: Any, **kwargs: Any) -> Any:
    """转交 PySide6 槽工厂。"""
    return importlib.import_module("PySide6.QtCore").Slot(*args, **kwargs)


def exec_loop(target: Any, *args: Any, **kwargs: Any) -> Any:
    """运行 Qt6 事件循环并返回退出码。"""
    return target.exec(*args, **kwargs)
