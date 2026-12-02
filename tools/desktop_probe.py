#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :desktop_probe.py
@时间    :2026/11/28 15:26:21
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :在指定真实 Qt 平台测量窗口 exposed 并保存截图。不得把 offscreen 当成物理显示延迟。
'''

from __future__ import annotations
import argparse
import json
import os
import sys
import time
from pathlib import Path


def main():
    """在指定真实桌面平台启动示例并记录窗口 exposed 时间与截图；不替代物理显示延迟测量。"""
    parser = argparse.ArgumentParser()
    parser.add_argument('--platform', required=True, choices=['xcb', 'wayland', 'windows', 'cocoa'])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--timeout', type=float, help='操作者指定等待秒数，默认持续等待窗口')
    args = parser.parse_args()
    os.environ['QT_QPA_PLATFORM'] = args.platform
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app/src'))
    started = time.perf_counter()
    from application import PyUpperApplication
    from utils.qt_compat import QtCore
    app = PyUpperApplication([])
    args.output.mkdir(parents=True, exist_ok=True)
    result = {'platform': app.qt_app.platformName(), 'kind': 'source window exposure; not physical display latency'}
    assert result['platform'] == args.platform
    timer = QtCore.QTimer()
    def check():
        """轮询窗口暴露状态；成功截图或超时后停止计时器并退出。"""
        window = app.mvvm_app.get_view('main')._window
        handle = window.windowHandle()
        if handle and handle.isExposed():
            result['window_exposed_ms'] = (time.perf_counter() - started) * 1000
            result['screenshot'] = window.grab().save(str(args.output / 'main.png'))
            timer.stop()
            app.quit()
        elif args.timeout is not None and time.perf_counter() - started > args.timeout:
            result['error'] = f'Window not exposed within {args.timeout} seconds'
            timer.stop()
            app.quit()
    timer.timeout.connect(check)
    timer.start(10)
    app.run()
    (args.output / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return 0 if result.get('screenshot') and 'error' not in result else 1


if __name__ == '__main__':
    raise SystemExit(main())
