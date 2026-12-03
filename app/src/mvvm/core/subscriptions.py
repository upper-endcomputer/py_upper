#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :subscriptions.py
@时间    :2026/12/03 14:00:00
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :为每次订阅建立独立身份，退订句柄只移除自己的登记。
'''

from typing import Callable, List


def subscribe(listeners: List[Callable], callback: Callable) -> Callable[[], None]:
    """将唯一回调包装加入原有通知列表，保持通知顺序和快照语义。"""
    def listener(*args, **kwargs):
        """转发本次订阅的通知，异常由原有通知方处理。"""
        return callback(*args, **kwargs)

    def unsubscribe():
        """幂等移除本次登记，不影响相同回调的其他订阅。"""
        if listener in listeners:
            listeners.remove(listener)

    listeners.append(listener)
    return unsubscribe
