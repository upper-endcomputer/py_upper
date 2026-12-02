#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :_types.py
@时间    :2026/09/30 14:31:46
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :定义 TOML 解析器的内部类型别名；不增加运行时业务依赖。
'''

from __future__ import annotations
# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from typing import Any, Callable, Tuple

# Type annotations
ParseFloat = Callable[[str], Any]
Key = Tuple[str, ...]
Pos = int
