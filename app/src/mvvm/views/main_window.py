#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :main_window.py
@时间    :2026/10/15 15:53:17
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :空白主窗口；具体应用在此添加控件与绑定。
'''

from __future__ import annotations

from mvvm.core import BaseViewModel
from mvvm.views.base_view import ViewBase

DEFAULT_WINDOW_SIZE = (480, 240)


class MainWindow(ViewBase):
    """模板窗口不预设业务状态、命令或子窗口。"""

    def __init__(self, viewmodel: BaseViewModel, title: str) -> None:
        """创建空白主窗口，名称由装配入口注入。"""
        super().__init__(viewmodel)
        from utils.qt_compat import QtWidgets  # 只在真的要建窗口时加载 binding

        window = QtWidgets.QMainWindow()
        window.setWindowTitle(title)
        window.resize(*DEFAULT_WINDOW_SIZE)
        self._window = window

    def show(self) -> None:
        """显示并激活窗口，避免冷启动后落在其他应用后面。"""
        self._window.show()
        # A cold start can take long enough that LaunchServices' activation
        # expires, leaving the new window behind the previously active app.
        # Both calls are harmless once the window is already frontmost.
        self._window.raise_()
        self._window.activateWindow()

    def close(self) -> None:
        """向 Qt 主窗口发送关闭请求。"""
        self._window.close()
