#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :diagnostics.py
@时间    :2026/11/29 22:03:22
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :应用诊断脱敏：保留异常类型与帧位置，不打印可能携带凭据的源码行和局部变量。
'''

from __future__ import annotations

import re
import sys
from pathlib import Path
import traceback

_FIELD = re.compile(r'''(?ix)(?<![\w-])((?:["']?)(?:token|password|passwd|api[_\ -]?key|cookie|authorization)(?:["']?)\s*[:=]\s*)("[^"\n]*"|'[^'\n]*'|[^\s,;&]+)''')
_HEADER = re.compile(r'(?im)\b(authorization|cookie)\s*:\s*[^\r\n]+')
_BEARER = re.compile(r'(?i)(\bauthorization\s*=\s*)(?:Bearer|Basic)\s+[^\s,;]+')
_HOME = re.compile(r'(?i)(?:/home/[^/\s]+|/Users/[^/\s]+|[A-Z]:[\\/]Users[\\/][^\\/\s]+)(?=[\\/]|\s|$)')


def redact(value):
    """隐藏敏感字段及用户目录前缀，保留非敏感错误码与路径尾部。"""
    text = str(value).replace(str(Path.home()), '~')
    text = _HOME.sub('~', text)
    text = _BEARER.sub(lambda m: m[1] + '***', text)
    text = _HEADER.sub(lambda m: m[1] + ': ***', text)
    return _FIELD.sub(lambda m: m[1] + '***', text)


def report_exception(context, error):
    """输出脱敏异常和 traceback 文件/行/函数，不改变原有异常控制流。"""
    print(redact(f'{context}: {type(error).__name__}: {error}'))
    for frame in traceback.extract_tb(error.__traceback__):
        print(redact(f'  File "{frame.filename}", line {frame.lineno}, in {frame.name}'))


def raise_cleanup_errors(message: str, errors: list[BaseException]) -> None:
    """只在清理失败时加载异常组。普通异常自动组成 ExceptionGroup，取消信号保留原类型。"""
    if sys.version_info < (3, 11):
        from exceptiongroup import BaseExceptionGroup
    else:
        from builtins import BaseExceptionGroup
    raise BaseExceptionGroup(message, errors)
