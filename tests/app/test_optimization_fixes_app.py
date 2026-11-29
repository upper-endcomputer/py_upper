# 中文维护说明：验证应用边界及测试归属，保持应用与构建器导入隔离。
"""Application regressions extracted without changing assertions."""
import asyncio
from types import SimpleNamespace
import pytest
from mvvm.async_lifecycle import AsyncLifecycle
from mvvm.mvvm_application import MVVMApplication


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
    with pytest.raises(RuntimeError, match='cleanup'):
        app.stop()
    assert calls == ['view', 'vm']
    assert not app.views and not app.viewmodels
    app.stop()

