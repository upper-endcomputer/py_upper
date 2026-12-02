#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :base_view.py
@时间    :2026/10/15 15:53:17
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :实现属性和命令绑定。双向绑定必须提供明确的读回路径。
'''

from typing import Any, Optional, Callable, List
from mvvm.core import BaseViewModel, PropertyChangedEvent


class MVVMBinding:
    """MVVM数据绑定 - 将UI控件与ViewModel属性绑定"""
    
    def __init__(self, viewmodel: BaseViewModel, property_name: str):
        """订阅指定 ViewModel 属性，并保存由本绑定管理的 UI 目标和退订句柄。"""
        self.viewmodel = viewmodel
        self.property_name = property_name
        self._ui_elements: List[Any] = []
        self._value_converters: List[Callable[[Any], Any]] = []
        if viewmodel.get_property(property_name) is None:
            raise ValueError(f"Unknown ViewModel property: {property_name}")
        # 绑定属性名而非属性对象，使同名属性替换沿用同一条通知链。
        self._unsubscribe = viewmodel.subscribe_property_changed(self._on_viewmodel_property_changed)

    def dispose(self) -> None:
        """解除订阅并释放控件引用。"""
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None
        self._ui_elements.clear()
        self._value_converters.clear()
    
    def add_ui_element(
        self,
        ui_element: Any,
        attribute_name: str = 'value',
        getter_name: Optional[str] = None,
    ) -> None:
        """添加UI元素到绑定

        attribute_name 要么是可写属性名（setattr），要么是 setter 方法名
        （QLabel.setText 这类，属性变化时被调用）。

        反向（UI → ViewModel）必须显式给出 getter_name：把 setter 名字反推成
        getter 是实现细节（Qt 里 setText/text、setWindowTitle/windowTitle 并不
        同形），猜错了就是静默读错值。
        """
        ui_info = {
            'element': ui_element,
            'attribute': attribute_name,
            'getter': getter_name,
        }
        self._update_element(ui_info, self._converted_value())
        self._ui_elements.append(ui_info)
    
    def add_value_converter(self, converter: Callable[[Any], Any]) -> None:
        """添加值转换器"""
        self._value_converters.append(converter)
        self._refresh()
    
    def _on_viewmodel_property_changed(self, event: PropertyChangedEvent) -> None:
        """ViewModel属性变化时更新UI"""
        if event.property_name == self.property_name:
            self._refresh()

    def _converted_value(self):
        """从当前属性读取值，初始同步和后续通知使用相同转换链。"""
        value = self.viewmodel.get_property_value(self.property_name)
        for converter in self._value_converters:
            value = converter(value)
        return value

    def _refresh(self):
        """将当前属性值同步到全部控件。"""
        value = self._converted_value()
        for ui_info in self._ui_elements:
            self._update_element(ui_info, value)

    @staticmethod
    def _update_element(ui_info, value):
        """调用 setter 或写入属性，不覆盖控件的方法。"""
        target = getattr(ui_info['element'], ui_info['attribute'])
        if callable(target):
            target(value)
        else:
            setattr(ui_info['element'], ui_info['attribute'], value)
    
    def update_viewmodel_from_ui(self) -> None:
        """从UI把第一个元素的值写回ViewModel"""
        if not self._ui_elements:
            return

        ui_info = self._ui_elements[0]
        getter_name = ui_info['getter']
        if getter_name is None:
            raise ValueError(
                f"binding {self.property_name!r} has no getter: "
                f"pass getter_name to add_ui_element() for two-way binding"
            )
        getter = getattr(ui_info['element'], getter_name)
        value = getter() if callable(getter) else getter
        self.viewmodel.set_property_value(self.property_name, value)


class CommandBinding:
    """命令绑定 - 将UI事件与ViewModel命令绑定"""
    
    def __init__(self, viewmodel: BaseViewModel, command_name: str):
        """定位 ViewModel 命令并初始化 UI 信号连接记录。"""
        self.viewmodel = viewmodel
        self.command_name = command_name
        self.command = getattr(viewmodel, f"{command_name}_command", None)
        if self.command is None:
            raise ValueError(f"Unknown ViewModel command: {command_name}")
        self._ui_elements: List[Any] = []
        self._connections: List[Any] = []
    
    def add_ui_element(self, ui_element: Any, event_name: str = 'clicked') -> None:
        """添加UI元素到绑定"""
        event_obj = getattr(ui_element, event_name)
        callback = lambda param=None: self.command.execute(param)
        event_obj.connect(callback)
        self._connections.append((event_obj, callback))
        self._ui_elements.append(ui_element)
    
    def execute(self, parameter: Any = None) -> None:
        """执行命令"""
        self.command.execute(parameter)

    def dispose(self) -> None:
        """断开信号，避免关闭后的控件继续触发命令。"""
        for signal, callback in self._connections:
            try:
                signal.disconnect(callback)
            except (RuntimeError, TypeError):
                # Qt 控件可能已经在关闭时销毁或自动断开连接。
                pass
        self._connections.clear()
        self._ui_elements.clear()


class ViewBase:
    """View基类 - 所有View应继承此类"""
    
    def __init__(self, viewmodel: Optional[BaseViewModel] = None):
        """保存可选 ViewModel 并创建本视图独占的绑定集合。"""
        self.viewmodel = viewmodel
        self._bindings: List[MVVMBinding] = []
        self._command_bindings: List[CommandBinding] = []
    
    def bind_property(
        self,
        property_name: str,
        ui_element: Any,
        attribute_name: str = 'value',
        getter_name: Optional[str] = None,
    ) -> MVVMBinding:
        """绑定ViewModel属性到UI元素（attribute_name 可为 setter 方法名）"""
        if not self.viewmodel:
            raise ValueError("ViewModel not set")
        
        binding = MVVMBinding(self.viewmodel, property_name)
        try:
            binding.add_ui_element(ui_element, attribute_name, getter_name)
        except Exception:
            binding.dispose()
            raise
        self._bindings.append(binding)
        return binding
    
    def bind_command(self, command_name: str, ui_element: Any, event_name: str = 'clicked') -> CommandBinding:
        """绑定ViewModel命令到UI事件"""
        if not self.viewmodel:
            raise ValueError("ViewModel not set")
        
        binding = CommandBinding(self.viewmodel, command_name)
        binding.add_ui_element(ui_element, event_name)
        self._command_bindings.append(binding)
        return binding
    
    def show(self) -> None:
        """显示View"""
        pass
    
    def close(self) -> None:
        """关闭View"""
        pass
    
    def dispose(self) -> None:
        """解除本视图的绑定；共享 ViewModel 由应用容器统一释放。"""
        for binding in self._bindings:
            binding.dispose()
        for binding in self._command_bindings:
            binding.dispose()
        self._bindings.clear()
        self._command_bindings.clear()
