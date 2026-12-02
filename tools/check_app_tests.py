#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :check_app_tests.py
@时间    :2026/11/29 08:40:43
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :复制纯应用及其独立测试，拒绝旧布局、基座导入和通过跳过掩盖的依赖。
'''

from __future__ import annotations

from builder.config import build_root

import argparse
import ast
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


def _string_value(node):
    """读取跨Python版本的AST字符串节点，不把运行期字符串漏出边界检查。"""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    old_string = getattr(ast, 'Str', None)
    return node.s if old_string is not None and isinstance(node, old_string) else None


def main():
    """静态检查边界后，在没有 tools/launcher 的副本实跑应用测试。"""
    parser = argparse.ArgumentParser(description="复制纯应用及其独立测试，拒绝旧布局、基座导入和通过跳过掩盖的依赖。")
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    if (root / 'app/tests').exists() or (root / 'app/pytest.ini').exists() or not (root / 'tests/app').is_dir():
        print('FAIL: obsolete layout; require tests/app and root pytest.ini')
        return 1
    for path in (root / 'tests/app').rglob('*.py'):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            names = [node.module or '', *(a.name for a in node.names)] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names] if isinstance(node, ast.Import) else []
            value = _string_value(node)
            strings = [value] if value is not None else []
            if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute)):
                function = node.func.id if isinstance(node.func, ast.Name) else node.func.attr
                if function in ('__import__', 'import_module') and node.args and 'builder' in str(_string_value(node.args[0])).split('.'):
                    print('FAIL: dynamic base import in', path)
                    return 1
            if any('builder' in n.split('.') for n in names) or any('launcher/' in s.lower().replace('\\', '/') or s.lower() == 'launcher' for s in strings):
                # 文档字符串只是说明；源码/动态导入字符串属于依赖边界。
                if value is not None and any(isinstance(parent, ast.Expr) and parent.value is node for parent in ast.walk(tree)):
                    continue
                print('FAIL: base dependency in', path)
                return 1
    temporary = build_root() / 'app-selftest'
    temporary.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='app-selftest-', dir=temporary) as directory:
        copy = Path(directory)
        for name in ('app', 'tests/app'):
            shutil.copytree(root / name, copy / name, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache'))
        shutil.copyfile(root / 'tests/conftest.py', copy / 'tests/conftest.py')
        (copy / 'pytest.ini').write_text('[pytest]\ntestpaths = tests/app\n', encoding='utf-8')
        report = copy / 'results.xml'
        result = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-rs', '--basetemp=' + str(copy / 'pytest-temp'), '--junitxml=' + str(report)], cwd=copy)
        if result.returncode:
            return result.returncode
        cases = list(ET.parse(report).iter('testcase'))
        errors = sum(c.find('error') is not None for c in cases)
        failures = sum(c.find('failure') is not None for c in cases)
        skips = [c.find('skipped') for c in cases if c.find('skipped') is not None]
        passed = len(cases) - errors - failures - len(skips)
        forbidden = any(any(t in ET.tostring(s, encoding='unicode').lower() for t in ('基座', 'builder', 'launcher', 'require_base', 'base', 'tools')) for s in skips)
        print(f'app-only: passed={passed}, skipped={len(skips)}, errors={errors}, failures={failures}, forbidden_skip={forbidden}')
        return int(errors != 0 or failures != 0 or passed <= 0 or forbidden)


if __name__ == '__main__':
    raise SystemExit(main())
