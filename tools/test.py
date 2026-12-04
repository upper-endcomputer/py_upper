#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test.py
@时间    :2026/12/04 12:00:00
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :为 CI 单元测试设置 60 秒进程硬超时；真实 E2E 单独运行。
'''

import os
import signal
import subprocess
import sys


def main():
    """超时终止整个测试进程组，避免子进程留在后台。"""
    options = {"start_new_session": True} if os.name != "nt" else {}
    process = subprocess.Popen([sys.executable, "-m", "pytest", *sys.argv[1:]], **options)
    try:
        return process.wait(timeout=60)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], check=True)
        else:
            os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        print("Unit tests exceeded the 60 second deadline", file=sys.stderr)
        return 124


if __name__ == "__main__":
    raise SystemExit(main())
