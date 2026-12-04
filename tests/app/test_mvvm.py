#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_mvvm.py
@时间    :2026/10/15 15:53:17
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证属性、命令和容器的生命周期。
'''

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from qt_fakes import install_fake_binding

SRC = Path(__file__).resolve().parents[2] / "app" / "src"


def test_mvvm_core_imports_without_qt():
    """验证不加载 Qt 时核心属性读写与变更通知仍可工作。"""
    import mvvm.core

    for name in ("BaseViewModel", "ObservableProperty", "PropertyChangedEvent",
                 "RelayCommand", "AsyncRelayCommand"):
        assert hasattr(mvvm.core, name), f"mvvm.core lost {name}"

    class Demo(mvvm.core.BaseViewModel):
        pass

    vm = Demo()
    prop = mvvm.core.ObservableProperty(42)
    vm._register_property("value", prop)
    assert vm.get_property_value("value") == 42
    vm.set_property_value("value", 7)
    assert vm.get_property_value("value") == 7
    events = []
    vm.subscribe_property_changed(lambda e: events.append(e.property_name))
    vm.set_property_value("value", 8)
    assert "value" in events


def test_mvvm_application_container():
    """验证容器注册、解析、启动和停止的完整对象生命周期。"""
    from mvvm.core import BaseViewModel
    from mvvm.mvvm_application import MVVMApplication
    from mvvm.views import ViewBase

    app = MVVMApplication()
    assert app.is_running is False

    viewmodel = BaseViewModel()
    view = ViewBase(viewmodel)
    app.register_viewmodel("main", viewmodel)
    app.register_view("main", view)
    assert app.get_viewmodel("main") is viewmodel
    assert app.get_view("main") is view

    app.start()
    assert app.is_running
    assert repr(app) == "MVVMApplication(viewmodels=1, views=1)"

    app.stop()
    assert not app.is_running
    assert app.get_viewmodel("main") is None
    assert app.get_view("main") is None


def test_disposing_one_view_preserves_the_shared_viewmodel():
    """验证释放一个视图不会清空共享 ViewModel 或其他视图的绑定。"""
    from types import SimpleNamespace
    from mvvm.core import BaseViewModel, ObservableProperty
    from mvvm.views import ViewBase

    vm = BaseViewModel()
    vm._register_property("value", ObservableProperty(0))
    first, second = ViewBase(vm), ViewBase(vm)
    first_widget, second_widget = SimpleNamespace(value=0), SimpleNamespace(value=0)
    first.bind_property("value", first_widget)
    second.bind_property("value", second_widget)
    events = []
    vm.subscribe_property_changed(lambda event: events.append(event.new_value))

    first.dispose()
    assert vm.set_property_value("value", 7)
    assert first_widget.value == 0
    assert second_widget.value == 7
    assert events == [7]


def test_container_disposes_shared_viewmodel_once_after_all_views():
    """验证先关闭和释放全部视图，再仅释放一次共享 ViewModel。"""
    from mvvm.core import BaseViewModel
    from mvvm.mvvm_application import MVVMApplication
    from mvvm.views import ViewBase

    events = []

    class VM(BaseViewModel):
        def dispose(self):
            """记录 ViewModel 的最终释放时机。"""
            events.append("vm.dispose")
            super().dispose()

    class View(ViewBase):
        def __init__(self, vm, name):
            """为测试视图保存名称和共享 ViewModel。"""
            super().__init__(vm)
            self.name = name

        def close(self):
            """记录当前命名视图的关闭事件。"""
            events.append(self.name + ".close")

        def dispose(self):
            """记录当前命名视图的绑定释放事件。"""
            events.append(self.name + ".dispose")
            super().dispose()

    app = MVVMApplication()
    vm = VM()
    app.register_viewmodel("shared", vm)
    for name in ("first", "second"):
        app.register_view(name, View(vm, name))
    app.stop()
    app.stop()
    assert events == ["first.close", "first.dispose", "second.close", "second.dispose", "vm.dispose"]


def test_a_binding_can_target_a_setter_method():
    """验证属性绑定能调用控件 setter，而不是覆盖该方法。

    ``bind_property(..., 'setText')`` has to call setText.

    setattr(label, 'setText', value) only shadows the method with an attribute:
    the widget never updates and nothing reports a problem.
    """
    from mvvm.core import BaseViewModel, ObservableProperty
    from mvvm.views import ViewBase

    class Label:
        def __init__(self):
            """创建保存显示文本的最小标签桩。"""
            self.text = ""

        def setText(self, value):  # noqa: N802 - Qt spelling
            """记录绑定传入的文本值。"""
            self.text = value

    viewmodel = BaseViewModel()
    viewmodel._register_property("message", ObservableProperty("a"))
    label = Label()
    ViewBase(viewmodel).bind_property("message", label, "setText")

    viewmodel.set_property_value("message", "b")
    assert label.text == "b"


def test_a_binding_can_target_a_plain_attribute():
    """验证绑定也支持直接赋值的普通控件属性。"""
    from mvvm.core import BaseViewModel, ObservableProperty
    from mvvm.views import ViewBase

    class Element:
        value = ""

    viewmodel = BaseViewModel()
    viewmodel._register_property("message", ObservableProperty("a"))
    element = Element()
    ViewBase(viewmodel).bind_property("message", element, "value")

    viewmodel.set_property_value("message", "b")
    assert element.value == "b"


def test_two_way_binding_needs_an_explicit_getter():
    """验证双向绑定通过显式 getter 读取控件状态。

    Guessing the getter from the setter name reads the wrong value in Qt."""
    from mvvm.core import BaseViewModel, ObservableProperty
    from mvvm.views import ViewBase

    class Field:
        text = "from the widget"

    viewmodel = BaseViewModel()
    viewmodel._register_property("message", ObservableProperty("a"))
    view = ViewBase(viewmodel)

    one_way = view.bind_property("message", Field(), "text")
    with pytest.raises(ValueError, match="getter_name"):
        one_way.update_viewmodel_from_ui()

    field = Field()
    two_way = view.bind_property("message", field, "text", getter_name="text")
    assert field.text == "a"
    field.text = "from the widget"
    two_way.update_viewmodel_from_ui()
    assert viewmodel.get_property_value("message") == "from the widget"


def test_mvvm_import_does_not_require_qt():
    # The framework itself must not pull any Qt binding at import time.
    """验证导入 MVVM 包不会提前导入任何 Qt binding。"""
    for name in list(sys.modules):
        if name.startswith(("PySide6", "PySide2", "PyQt6", "PyQt5")):
            del sys.modules[name]
    import importlib
    importlib.import_module("mvvm")
    importlib.import_module("mvvm.mvvm_application")
    assert not any(
        name.startswith(("PySide6", "PySide2", "PyQt6", "PyQt5"))
        for name in sys.modules
    )


def test_registered_properties_keep_names_and_notifications():
    """直接构造属性后，由注册入口统一赋名并继续转发变更通知。"""
    from mvvm.core import BaseViewModel, ObservableProperty

    vm = BaseViewModel()
    properties = {"value": ObservableProperty(0), "enabled": ObservableProperty(False)}
    for name, prop in properties.items():
        vm._register_property(name, prop)
    events = []
    vm.subscribe_property_changed(events.append)
    for name, value in (("value", 7), ("enabled", True)):
        assert vm.get_property(name) is properties[name]
        assert vm.set_property_value(name, value)
        assert events[-1].property_name == name
        assert vm.get_property_value(name) == value
    vm.dispose()
    properties["value"].set_value(8)
    assert len(events) == 2


def test_every_mvvm_module_imports(monkeypatch):
    """遍历导入全部 MVVM 模块，发现循环导入和遗漏依赖。

    Every module in the tree must be importable.

    Import every module to catch circular imports and missing dependencies.
    """
    import importlib

    install_fake_binding(monkeypatch, {"PySide6": {"QtCore": {}, "QtGui": {}, "QtWidgets": {}}})

    imported = []
    for path in sorted((SRC / "mvvm").rglob("*.py")):
        parts = list(path.relative_to(SRC).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        imported.append(importlib.import_module(".".join(parts)))
    assert len(imported) >= 8


def test_binding_syncs_initial_replacement_and_converted_values():
    """绑定按名称订阅，替换属性、转换值和释放后的行为保持一致。"""
    from types import SimpleNamespace
    from mvvm.core import BaseViewModel, ObservableProperty
    from mvvm.views import ViewBase
    vm = BaseViewModel()
    old = ObservableProperty(42)
    vm._register_property('value', old)
    vm._register_property('other', ObservableProperty(0))
    widget = SimpleNamespace(value=-1)
    view = ViewBase(vm)
    binding = view.bind_property('value', widget)
    assert widget.value == 42
    binding.add_value_converter(lambda value: value * 2)
    assert widget.value == 84
    vm.set_property_value('other', 10)
    assert widget.value == 84
    vm._register_property('value', ObservableProperty(100))
    assert widget.value == 200
    old.set_value(-1)
    assert widget.value == 200
    vm.set_property_value('value', 101)
    assert widget.value == 202
    view.dispose()
    vm.set_property_value('value', 102)
    assert widget.value == 202


def test_binding_errors_fail_during_assembly_without_retaining_subscription():
    """名称或控件接口错误显式失败，失败绑定不能遗留 ViewModel 订阅。"""
    from types import SimpleNamespace
    from mvvm.core import BaseViewModel, ObservableProperty, RelayCommand
    from mvvm.views import ViewBase
    vm = BaseViewModel()
    vm._register_property('value', ObservableProperty(1))
    view = ViewBase(vm)
    with pytest.raises(ValueError, match='Unknown ViewModel property'):
        view.bind_property('typo', SimpleNamespace(value=0))
    with pytest.raises(AttributeError):
        view.bind_property('value', object())
    assert not vm._property_changed_listeners
    assert not view._bindings
    with pytest.raises(ValueError, match='Unknown ViewModel command'):
        view.bind_command('typo', object())
    vm.action_command = RelayCommand(lambda value: None)
    with pytest.raises(AttributeError):
        view.bind_command('action', object())
    assert not view._command_bindings



def test_container_rejects_replacement_and_aliases():
    """容器拒绝覆盖和同对象别名，保证每个拥有的对象只释放一次。"""
    import pytest
    from mvvm.mvvm_application import MVVMApplication
    from mvvm.core.base_view_model import BaseViewModel
    container = MVVMApplication()
    first, second = BaseViewModel(), BaseViewModel()
    container.register_viewmodel('main', first)
    with pytest.raises(ValueError, match='Duplicate'):
        container.register_viewmodel('main', second)
    with pytest.raises(ValueError, match='Duplicate'):
        container.register_viewmodel('alias', first)
    assert container.get_viewmodel('main') is first
    container.stop()
