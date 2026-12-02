#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :diagnostics.py
@时间    :2026/11/29 16:09:39
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :统一诊断脱敏：只改变显示文本，不改变请求、命令参数或异常控制流。
'''

from __future__ import annotations

import re
from urllib.parse import unquote, urlsplit, urlunsplit

_URL = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s<>\"']+")
_SECRET = re.compile(r'(token|secret|password|passwd|credential|signature|api[_-]?key|authorization|egg[_-]?key)', re.I)
_OPTION = re.compile(r'(--[\w-]+)(=|\s+)([^\s]+)')


def redact(value: object) -> str:
    """隐藏 URL 用户信息、敏感查询值和敏感命令选项；保留定位与错误原因。"""
    def url(match):
        raw = match.group()
        parts = urlsplit(raw)
        host = parts.netloc.rsplit('@', 1)[-1]
        if '@' in parts.netloc:
            host = '***@' + host
        query = []
        for field in parts.query.split('&'):
            key, separator, val = field.partition('=')
            query.append(key + separator + ('***' if separator and _SECRET.search(unquote(key)) else val))
        return urlunsplit((parts.scheme, host, parts.path, '&'.join(query), parts.fragment))

    text = _URL.sub(url, str(value))
    return _OPTION.sub(lambda m: m[1] + m[2] + ('***' if _SECRET.search(m[1]) else m[3]), text)
