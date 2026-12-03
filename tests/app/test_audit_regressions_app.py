#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_audit_regressions_app.py
@时间    :2026/11/29 01:15:46
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证订阅者解除绑定、属性替换以及视图销毁时的资源释放。
'''

import gc
import weakref
from types import SimpleNamespace
import pytest
from mvvm.core import AsyncRelayCommand, BaseViewModel, ObservableProperty, RelayCommand
from mvvm.views import ViewBase


@pytest.mark.parametrize('kind', ['property', 'viewmodel', 'command', 'async_command'])
def test_self_unsubscribe_does_not_skip_next_listener(kind):
    """验证监听器在通知中取消自己时，后续监听器仍收到事件。"""
    calls = []
    if kind == 'property':
        obj = ObservableProperty(0)
        subscribe = obj.subscribe
        notify = lambda: obj.set_value(1)
    elif kind == 'viewmodel':
        obj = BaseViewModel()
        obj._register_property('value', ObservableProperty(0))
        subscribe = obj.subscribe_property_changed
        notify = lambda: obj.set_property_value('value', 1)
    else:
        obj = (RelayCommand if kind == 'command' else AsyncRelayCommand)(lambda _: None)
        subscribe = obj.subscribe_can_execute_changed
        notify = obj.notify_can_execute_changed

    def first(*args):
        """记录首个通知并立即取消自身订阅。"""
        calls.append('first')
        unsubscribe()

    unsubscribe = subscribe(first)
    subscribe(lambda *args: calls.append('second'))
    notify()
    assert calls == ['first', 'second']



def test_disposed_viewmodel_is_not_retained_by_external_property():
    """验证释放后的 ViewModel 不再被外部属性订阅持有。"""
    prop = ObservableProperty(0)
    vm = BaseViewModel()
    vm._register_property('value', prop)
    ref = weakref.ref(vm)
    vm.dispose()
    vm.dispose()
    del vm
    gc.collect()
    assert ref() is None
    prop.set_value(1)



def test_replaced_property_stops_notifying_viewmodel():
    """验证替换属性会解绑旧属性，只传播新属性变化。"""
    vm = BaseViewModel()
    old = ObservableProperty(0)
    new = ObservableProperty(0)
    changes = []
    vm.subscribe_property_changed(lambda event: changes.append(event.new_value))
    vm._register_property('value', old)
    vm._register_property('value', new)
    old.set_value(1)
    new.set_value(2)
    assert changes == [2]



def test_disposed_view_releases_property_and_command_bindings():
    """验证视图释放后属性、命令和信号绑定全部解除且对象可回收。"""
    class Signal:
        def __init__(self):
            """创建可观测的测试信号处理器列表。"""
            self.callbacks = []

        def connect(self, callback):
            """登记回调，用于检查视图建立的信号绑定。"""
            self.callbacks.append(callback)

        def disconnect(self, callback):
            """移除回调，用于检查视图释放是否正确解绑。"""
            self.callbacks.remove(callback)

        def emit(self):
            """遍历当前回调快照，模拟允许回调中解绑的信号。"""
            for callback in tuple(self.callbacks):
                callback()

    vm = BaseViewModel()
    prop = ObservableProperty(0)
    vm._register_property('value', prop)
    calls = []
    vm.action_command = RelayCommand(lambda _: calls.append('called'))
    widget = SimpleNamespace(value=0, clicked=Signal())
    view = ViewBase(vm)
    binding = view.bind_property('value', widget)
    command_binding = view.bind_command('action', widget)
    references = [weakref.ref(binding), weakref.ref(command_binding)]
    widget.clicked.emit()
    prop.set_value(1)
    assert calls == ['called'] and widget.value == 1
    view.dispose()
    view.dispose()
    del binding, command_binding
    gc.collect()
    prop.set_value(2)
    widget.clicked.emit()
    assert widget.value == 1
    assert calls == ['called']
    assert all(ref() is None for ref in references)



def test_application_stop_disposes_registered_views():
    """验证应用停止会先关闭已注册视图，再释放其绑定。"""
    from mvvm.mvvm_application import MVVMApplication

    class View(ViewBase):
        def __init__(self):
            """初始化视图生命周期事件记录。"""
            super().__init__()
            self.events = []

        def close(self):
            """记录窗口关闭动作以检查清理顺序。"""
            self.events.append('close')

        def dispose(self):
            """记录绑定释放动作以检查清理顺序。"""
            self.events.append('dispose')
            super().dispose()

    app = MVVMApplication()
    view = View()
    app.register_view('main', view)
    app.stop()
    app.stop()
    assert view.events == ['close', 'dispose']



@pytest.mark.parametrize('kind', ['property', 'viewmodel', 'command', 'async_command'])
@pytest.mark.parametrize('resubscribe', [False, True])
def test_unsubscribe_only_removes_its_own_registration(kind, resubscribe):
    """重复退订旧句柄不能移除同一回调的其他订阅或后续新订阅。"""
    calls = []
    callback = lambda *args: calls.append('called')
    if kind == 'property':
        obj = ObservableProperty(0)
        subscribe = obj.subscribe
        notify = lambda: obj.set_value(1)
    elif kind == 'viewmodel':
        obj = BaseViewModel()
        obj._register_property('value', ObservableProperty(0))
        subscribe = obj.subscribe_property_changed
        notify = lambda: obj.set_property_value('value', 1)
    else:
        obj = (RelayCommand if kind == 'command' else AsyncRelayCommand)(lambda _: None)
        subscribe = obj.subscribe_can_execute_changed
        notify = obj.notify_can_execute_changed

    first = subscribe(callback)
    if resubscribe:
        first()
    second = subscribe(callback)
    first()
    first()
    notify()
    assert calls == ['called']
    second()
    second()
