# 中文维护说明：在创建构建上下文时确定应用根目录；支持命令行、环境变量和默认模板路径。
# 注释规范：docs/COMMENTING_GUIDE.md；修改行为时同步更新边界回归。
"""Application root selection for the build tool.

The build tool is deliberately independent of the bundled application template.
An application is a directory containing ``pyproject.toml`` and ``src/``; it
may live at ``<repo>/app`` (the default template), at the repository root, or
anywhere else on disk.

Application selection happens after CLI parsing, when BuildContext is created.
"""
from __future__ import annotations

import os
from pathlib import Path

APP_DIR_ENV = "BUILDER_APP_DIR"


def resolve_app_dir(value: str) -> Path:
    """展开用户目录并相对调用方当前目录解析应用路径；返回规范绝对路径。

Resolve a user-supplied application directory against the caller's cwd.
    """
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    return path.resolve()


def selected_app_dir(default: Path) -> Path:
    """读取应用目录环境变量；未指定时使用传入默认目录。

Return the environment-selected app directory, or *default*.
    """
    value = os.environ.get(APP_DIR_ENV)
    return resolve_app_dir(value) if value else default
