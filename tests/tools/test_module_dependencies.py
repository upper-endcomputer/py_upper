#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_module_dependencies.py
@时间    :2026/12/01 14:03:48
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :以真实导入图验证构建模块边界，包含函数内导入，防止用延迟导入隐藏循环。
'''

import ast
from importlib.util import resolve_name
from pathlib import Path


def test_builder_import_graph_has_no_cycles():
    """共享配置和签名操作保持单向依赖；新增环须修正职责而非扩大白名单。"""
    root = Path(__file__).resolve().parents[2] / 'tools'
    modules = {}
    for path in (root / 'builder').rglob('*.py'):
        parts = list(path.relative_to(root).with_suffix('').parts)
        if parts[-1] == '__init__':
            parts.pop()
        modules['.'.join(parts)] = path
    graph = {name: set() for name in modules}
    for name, path in modules.items():
        package = name if path.name == '__init__.py' else name.rpartition('.')[0]
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Import):
                imports = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = resolve_name('.' * node.level + (node.module or ''), package) if node.level else (node.module or '')
                imports = [base] + [base + '.' + alias.name for alias in node.names]
            else:
                continue
            graph[name].update(item for item in imports if item in modules and item != name)
    visited = set()

    def visit(name, trail):
        assert name not in trail, 'Circular builder imports: ' + ' -> '.join(trail + [name])
        if name in visited:
            return
        for dependency in sorted(graph[name]):
            visit(dependency, trail + [name])
        visited.add(name)

    for name in sorted(graph):
        visit(name, [])
