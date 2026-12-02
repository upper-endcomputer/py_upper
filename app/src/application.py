#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :application.py
@时间    :2026/10/15 15:53:17
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :模板装配入口；业务模型、服务和 ViewModel 由具体应用按需添加。
'''

from __future__ import annotations

import os

from mvvm.core import BaseViewModel
from mvvm.mvvm_bootstrap import MVVMQtApplication
from mvvm.views.main_window import MainWindow
from utils.paths import app_name

# Set by the build tool's smoke step and by CI: build the real window, pump the
# event loop once and exit instead of blocking on a window server.
HEADLESS_ENV = "BUILDER_HEADLESS"


class PyUpperApplication(MVVMQtApplication):
    """最小应用装配：一个 ViewModel 和一个主窗口。"""

    def initialize_viewmodels(self) -> None:
        """注册无预设业务状态的 ViewModel。"""
        self.mvvm_app.register_viewmodel("main", BaseViewModel())

    def initialize_views(self) -> None:
        """将配置名称直接注入主窗口，避免额外配置模型或状态副本。"""
        application = self.mvvm_app
        viewmodel = application.get_viewmodel("main")
        application.register_view("main", MainWindow(viewmodel, app_name()))


def run_gui() -> int:
    """创建真实 Qt 对象图并运行；headless 处理一轮事件后退出，不验证桌面首帧。

    Open the Qt main window.

    This is the real Qt check for a packaged application: it builds the whole
    MVVM object graph on top of the detected Qt binding, so a broken Qt payload
    (missing platform plugin, unresolved Qt framework, unusable binding runtime)
    fails here instead of silently shipping.
    """
    headless = os.environ.get(HEADLESS_ENV) == "1"
    if headless:
        # No window server in CI; the offscreen plugin still exercises the
        # whole Qt stack. An explicit QT_QPA_PLATFORM always wins.
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    application = PyUpperApplication()
    result = application.run(headless=headless)
    if headless:
        print("GUI OK", application.qt_app.platformName())
    return result


def main() -> int:
    """运行模板窗口，返回事件循环退出码。

    Packaged application entry point."""
    return run_gui()
