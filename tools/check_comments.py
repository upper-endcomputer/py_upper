#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :check_comments.py
@时间    :2026/11/28 22:46:36
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :检查中文维护说明和逐文件索引；只读检查，不自动生成注释。
'''

from __future__ import annotations

import ast
from datetime import datetime
import io
from pathlib import Path
import re
import subprocess
import tokenize


PYTHON_HEADER = re.compile(
    r"#!/usr/bin/env python\n# -\*- encoding: utf-8 -\*-\n'''\n"
    r"@文件    :(?P<filename>[^\n]+)\n"
    r"@时间    :(?P<date>[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2})\n"
    r"@作者    :\S[^\n]*\n@版本    :(?P<version>[^\n]+)\n@邮箱    :[^@\s]+@[^@\s]+\n"
    r"@说明    :(?P<description>[^\n]+)(?:\n\n[\s\S]+)?\n'''\Z",
)


def python_header_error(path, text):
    """检查模块文件头和中文职责摘要，允许摘要后附有多行文档。"""
    module = ast.parse(text, filename=str(path))
    if ast.get_docstring(module, clean=False) is None:
        return '缺少 Python 文件头'
    # tokenize 在 Python 3.7 也提供字符串的结束行。
    token = next(t for t in tokenize.generate_tokens(io.StringIO(text).readline)
                 if t.type == tokenize.STRING)
    header = '\n'.join(text.splitlines()[:token.end[0]])
    match = PYTHON_HEADER.fullmatch(header)
    if not match:
        return 'Python 文件头格式不符合规范'
    if match['filename'] != path.name:
        return '文件头名称与实际文件名不符'
    if not match['version'].strip():
        return '文件头版本为空'
    try:
        datetime.strptime(match['date'], '%Y/%m/%d %H:%M:%S')
    except ValueError:
        return '文件头时间无效'
    if not re.search(r'[\u4e00-\u9fff]', match['description']):
        return '文件头缺少中文职责说明'
    return None


def main():
    """检查全部Git项目文件（含未跟踪新增文件）；不按目录或扩展名白名单筛选。"""
    root = Path(__file__).resolve().parents[1]
    files = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root).decode().split('\0')
    index = (root / 'docs/FILE_MAINTENANCE_INDEX.md').read_text(encoding='utf-8')
    # Git 索引仍包含工作区已删除的文件；重命名审查只检查当前实际项目文件。
    deleted = set(subprocess.check_output(['git', 'ls-files', '--deleted', '-z'], cwd=root).decode().split('\0'))
    errors = []
    count = 0
    for name in filter(None, files):
        if name in deleted:
            continue
        count += 1
        path = root / name
        if f'](../{name})' not in index:
            errors.append(f'{name}: 缺少索引条目')
        text = path.read_text(encoding='utf-8')
        if path.suffix == '.py':
            error = python_header_error(path, text)
            if error:
                errors.append(f'{name}: {error}')
        elif path.suffix in {'.c', '.cpp', '.h'}:
            if not re.search(r'/\*\*.*?@brief[^\n]*[\u4e00-\u9fff].*?\*/', text, re.S):
                errors.append(f'{name}: 缺少中文 Doxygen 文件说明')
    print(f'检查 {count} 个项目文件，发现 {len(errors)} 个问题')
    for error in errors:
        print(error)
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
