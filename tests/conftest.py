#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :conftest.py
@时间    :2026/11/29 01:13:11
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :共享仓库路径；不读取构建配置，应用源码固定为根 app/src。
'''

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools", ROOT / "app" / "src"):
    sys.path.insert(0, str(path))
