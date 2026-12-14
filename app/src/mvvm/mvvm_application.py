#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :mvvm_application.py
@时间    :2026/10/15 15:53:17
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :保存视图与 ViewModel 注册关系。停止时逐项尝试清理并汇总失败。
'''

from __future__ import annotations

import sys
from typing import Dict, Optional

from mvvm.core import BaseViewModel
from mvvm.views import ViewBase


class MVVMApplication:
    """MVVM 应用容器：持有 ViewModel/View 注册表与唯一生命周期状态"""

    def __init__(self) -> None:
        """建立应用独占的视图与 ViewModel 容器。"""
        self.viewmodels: Dict[str, BaseViewModel] = {}
        self.views: Dict[str, ViewBase] = {}
        self._is_running = False

    # --- ViewModel 注册表 -------------------------------------------------
    def register_viewmodel(self, name: str, viewmodel: BaseViewModel) -> None:
        """按名字注册 ViewModel"""
        if name in self.viewmodels or any(item is viewmodel for item in self.viewmodels.values()):
            raise ValueError("Duplicate viewmodel registration: " + name)
        self.viewmodels[name] = viewmodel

    def get_viewmodel(self, name: str) -> Optional[BaseViewModel]:
        """获取已注册的 ViewModel"""
        return self.viewmodels.get(name)

    # --- View 注册表 ------------------------------------------------------
    def register_view(self, name: str, view: ViewBase) -> None:
        """按名字注册 View"""
        if name in self.views or any(item is view for item in self.views.values()):
            raise ValueError("Duplicate view registration: " + name)
        self.views[name] = view

    def get_view(self, name: str) -> Optional[ViewBase]:
        """获取已注册的 View"""
        return self.views.get(name)

    # --- 生命周期 ---------------------------------------------------------
    def start(self) -> None:
        """启动应用：置位运行标记并显示所有已注册的 View"""
        self._is_running = True
        for view in self.views.values():
            view.show()

    def stop(self) -> None:
        """停止应用并释放视图与 ViewModel"""
        self._is_running = False
        self._cleanup()

    def _cleanup(self) -> None:
        """先清空注册表再逐项关闭视图与释放 ViewModel；收集异常后统一报告。"""
        views, viewmodels = list(self.views.values()), list(self.viewmodels.values())
        self.views.clear()
        self.viewmodels.clear()
        errors = []
        callbacks = [callback for view in views for callback in (view.close, view.dispose)]
        callbacks.extend(viewmodel.dispose for viewmodel in viewmodels)
        for callback in callbacks:
            try:
                callback()
            except Exception as exc:
                errors.append(exc)
        if errors:
            if sys.version_info < (3, 11):
                from exceptiongroup import ExceptionGroup
            else:
                from builtins import ExceptionGroup
            raise ExceptionGroup("Application cleanup failed", errors)

    @property
    def is_running(self) -> bool:
        """应用是否处于运行状态"""
        return self._is_running

    def __repr__(self) -> str:
        """显示注册的视图和 ViewModel 数量，供生命周期诊断。"""
        return f"MVVMApplication(viewmodels={len(self.viewmodels)}, views={len(self.views)})"
