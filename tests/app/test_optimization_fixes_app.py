#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_optimization_fixes_app.py
@时间    :2026/11/29 01:15:46
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证异步关闭可以共享清理任务，以及视图清理失败后仍会清理其他对象。
'''

import asyncio
import sys
from types import SimpleNamespace
import pytest
from mvvm.async_lifecycle import AsyncLifecycle
from mvvm.mvvm_application import MVVMApplication

if sys.version_info < (3, 11):
    from exceptiongroup import ExceptionGroup


def test_concurrent_close_and_cancelled_waiter():
    """验证并发关闭和等待方取消不会重复关闭资源。"""
    async def scenario():
        """协调两个关闭等待者并确认底层服务只清理一次。"""
        owner = AsyncLifecycle()
        entered, finish = asyncio.Event(), asyncio.Event()
        calls = []
        async def closer():
            """通过异步屏障控制关闭完成时机，暴露等待者取消窗口。"""
            calls.append(1)
            entered.set()
            await finish.wait()
        owner.register_close(closer)
        first = asyncio.create_task(owner.aclose())
        await entered.wait()
        second = asyncio.create_task(owner.aclose())
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        finish.set()
        await second
        await owner.aclose()
        assert calls == [1]
    asyncio.run(scenario())



def test_cleanup_continues_after_view_failure():
    """验证视图清理失败后仍释放 ViewModel 并清空注册表。"""
    app = MVVMApplication()
    calls = []
    def fail():
        """记录视图清理并注入异常，检查后续清理是否继续。"""
        raise ValueError('close failed')
    app.views['bad'] = SimpleNamespace(close=fail, dispose=lambda: calls.append('view'))
    app.viewmodels['vm'] = SimpleNamespace(dispose=lambda: calls.append('vm'))
    with pytest.raises(ExceptionGroup, match='cleanup'):
        app.stop()
    assert calls == ['view', 'vm']
    assert not app.views and not app.viewmodels
    app.stop()

