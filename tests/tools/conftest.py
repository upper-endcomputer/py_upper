#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :conftest.py
@时间    :2026/11/29 22:03:22
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :构建器测试显式建立每例上下文，应用独立测试不依赖此 fixture。
'''

import pytest

from builder.config import BuildContext, use_context


@pytest.fixture(autouse=True)
def build_context():
    """隔离各测试的配置快照，避免前一用例的输入泄漏。"""
    with use_context(BuildContext.create()) as context:
        yield context
