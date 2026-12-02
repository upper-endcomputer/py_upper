#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :command.py
@时间    :2026/10/15 15:53:17
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :封装同步和异步命令，向订阅者通知可执行状态的变化。
'''

from utils.diagnostics import report_exception

from typing import Callable, Any, Optional, Coroutine
from inspect import signature


def _adapt_predicate(callback):
    """注册时适配无参回调；执行中的 TypeError 必须作为业务异常报告。"""
    if callback is None:
        return lambda parameter: True
    parameters = signature(callback)
    try:
        parameters.bind(None)
    except TypeError:
        parameters.bind()
        return lambda parameter: callback()
    return callback


class RelayCommand:
    """中继命令 - 将命令操作委托给外部方法"""
    
    def __init__(
        self,
        execute: Callable[..., None],
        can_execute: Optional[Callable[..., bool]] = None
    ):
        """绑定命令回调及其执行条件。

        Args:
            execute: 接受命令参数的同步回调。
            can_execute: 可选的执行条件，可接受命令参数或无参数。
        """
        self._execute = execute
        self._can_execute = _adapt_predicate(can_execute)
        self._can_execute_changed_listeners = []
    
    def can_execute(self, parameter: Any = None) -> bool:
        """判断命令是否可以执行"""
        try:
            return self._can_execute(parameter)
        except Exception as e:
            report_exception("Error checking command execution", e)
            return False
    
    def execute(self, parameter: Any = None) -> None:
        """执行命令"""
        try:
            if self.can_execute(parameter):
                self._execute(parameter)
        except Exception as e:
            report_exception("Error executing command", e)
    
    def subscribe_can_execute_changed(self, callback: Callable) -> Callable[[], None]:
        """订阅命令的可执行状态变化，返回退订函数。"""
        self._can_execute_changed_listeners.append(callback)
        return lambda: self._can_execute_changed_listeners.remove(callback) if callback in self._can_execute_changed_listeners else None
    
    def notify_can_execute_changed(self) -> None:
        """通知命令执行状态已变化"""
        for listener in tuple(self._can_execute_changed_listeners):
            try:
                listener()
            except Exception as e:
                report_exception("Error in can_execute_changed listener", e)


class AsyncRelayCommand:
    """异步中继命令 - 支持异步执行"""
    
    def __init__(
        self,
        execute: Callable[..., Coroutine],
        can_execute: Optional[Callable[..., bool]] = None,
        task_owner=None,
    ):
        """绑定异步命令及其任务管理器。

        Args:
            execute: 接受命令参数并返回协程的回调。
            can_execute: 可选的执行条件，可接受命令参数或无参数。
            task_owner: 可选的任务管理器，负责调度运行中事件循环上的命令。
        """
        self._task_owner = task_owner
        self._pending_task = None
        self._execute = execute
        self._can_execute = _adapt_predicate(can_execute)
        self._is_executing = False
        self._can_execute_changed_listeners = []
    
    @property
    def is_executing(self) -> bool:
        """判断是否正在执行"""
        return self._is_executing
    
    def can_execute(self, parameter: Any = None) -> bool:
        """判断命令是否可以执行"""
        if self._is_executing:
            return False
        try:
            return self._can_execute(parameter)
        except Exception as e:
            report_exception("Error checking command execution", e)
            return False
    
    async def execute_async(self, parameter: Any = None) -> None:
        """异步执行命令"""
        if not self.can_execute(parameter):
            return
        
        try:
            self._is_executing = True
            self.notify_can_execute_changed()
            await self._execute(parameter)
        except Exception as e:
            report_exception("Error executing async command", e)
        finally:
            self._is_executing = False
            self.notify_can_execute_changed()
    
    def execute(self, parameter: Any = None) -> None:
        """同步执行异步命令（需要在事件循环中运行）"""
        if not self.can_execute(parameter) or (self._pending_task is not None and not self._pending_task.done()):
            return
        import asyncio

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 如果事件循环正在运行，需要使用 create_task
                self._pending_task = (self._task_owner.create_task(self.execute_async(parameter))
                                      if self._task_owner is not None else
                                      loop.create_task(self.execute_async(parameter)))
            else:
                # 否则直接运行
                loop.run_until_complete(self.execute_async(parameter))
        except Exception as e:
            report_exception("Error executing async command", e)
    
    def subscribe_can_execute_changed(self, callback: Callable) -> Callable[[], None]:
        """订阅命令状态变化"""
        self._can_execute_changed_listeners.append(callback)
        return lambda: self._can_execute_changed_listeners.remove(callback) if callback in self._can_execute_changed_listeners else None
    
    def notify_can_execute_changed(self) -> None:
        """通知命令状态已变化"""
        for listener in tuple(self._can_execute_changed_listeners):
            try:
                listener()
            except Exception as e:
                report_exception("Error in can_execute_changed listener", e)
