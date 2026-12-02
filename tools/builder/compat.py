#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :compat.py
@时间    :2026/09/30 14:31:46
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :适配宿主 Python 的标准库差异。宿主版本与被打包的目标 Python 版本独立。
'''

from __future__ import annotations

try:  # Python 3.11+
    import tomllib as tomllib
except ModuleNotFoundError:  # Python 3.8-3.10
    from ._vendor import tomli as tomllib

__all__ = ["tomllib"]
