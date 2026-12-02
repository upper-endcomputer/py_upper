#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :conftest.py
@时间    :2026/09/30 14:13:39
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :全仓收集项目测试：以Git文件归属为边界，不维护测试目录白名单。
'''

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
PROJECT_FILES = set(subprocess.check_output(
    ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
    cwd=ROOT, text=True,
).split('\0'))
PROJECT_FILES.discard('')
PROJECT_DIRECTORIES = {parent.as_posix() for name in PROJECT_FILES
                       for parent in Path(name).parents}


def pytest_ignore_collect(collection_path, config):
    """生成树和第三方安装树不属于项目源码；任意目录中的项目文件均参与收集。"""
    path = Path(str(collection_path))
    name = path.relative_to(ROOT).as_posix()
    return name not in (PROJECT_DIRECTORIES if path.is_dir() else PROJECT_FILES)
