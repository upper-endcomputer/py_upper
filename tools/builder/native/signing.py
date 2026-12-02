#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :signing.py
@时间    :2026/12/01 14:03:48
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :共享 Mach-O 签名操作；编译和发布阶段使用同一实现。
'''

from __future__ import annotations

import shutil
import subprocess
from .inspect import inspect


def sign_macos_files(paths, identity):
    """对可加载 Mach-O 和嵌套 bundle 从内到外签名；调用者负责最后对外层应用封签。"""
    tool = shutil.which("codesign")
    if not tool:
        raise RuntimeError("macOS release requires codesign")
    for path in sorted(paths, key=lambda p: len(p.parts), reverse=True):
        if path.is_dir() and not path.is_symlink() and path.suffix in {".framework", ".app", ".xpc"}:
            subprocess.run([tool, "--force", "--timestamp", "--options", "runtime",
                            "--sign", identity, str(path)], check=True)
            continue
        if not path.is_file() or path.is_symlink():
            continue
        try:
            info = inspect(path)
        except (OSError, ValueError):
            continue
        if info.loadable and info.format.startswith("Mach-O"):
            subprocess.run([tool, "--force", "--timestamp", "--options", "runtime",
                            "--sign", identity, str(path)], check=True)
