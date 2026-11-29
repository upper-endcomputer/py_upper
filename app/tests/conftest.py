# 中文维护说明：为测试提供统一导入路径和假 Qt fixture；假对象验证装配，不能替代真实平台运行。
# 维护索引：docs/FILE_MAINTENANCE_INDEX.md
# 注释规范：docs/COMMENTING_GUIDE.md；修改行为时同步更新边界回归。
from __future__ import annotations

import sys
import types
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parent
# 基座测试需要工具与仓库根；应用源码始终固定到相邻 src，不读取构建配置。
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(APP / "src"))

QT_BINDINGS = ("PySide6", "PyQt6", "PySide2", "PyQt5")


def install_fake_binding(monkeypatch, bindings: dict[str, dict[str, dict[str, object]]]):
    """隔离注入假 Qt 包并重置 binding 缓存；只验证装配行为，不证明真实 GUI 可运行。

    Install fake Qt packages in sys.modules for one test.

    Every binding the caller did not fake is shadowed with ``None``: importing a
    module set to None raises ImportError, so detection lands on the fake one
    even on a machine that has a real binding installed. The shim's
    process-global cache is reset too, or the fake leaks into later tests.
    """
    from utils import qt_compat

    for name in QT_BINDINGS:
        if name not in bindings:
            monkeypatch.setitem(sys.modules, name, None)
    for name, submodules in bindings.items():
        package = types.ModuleType(name)
        package.__path__ = []
        monkeypatch.setitem(sys.modules, name, package)
        for submodule, members in submodules.items():
            module = types.ModuleType(f"{name}.{submodule}")
            for member, value in members.items():
                setattr(module, member, value)
            monkeypatch.setitem(sys.modules, f"{name}.{submodule}", module)
    monkeypatch.setattr(qt_compat, "_binding", None)
    monkeypatch.setattr(qt_compat, "_modules", {})
    return qt_compat


def require_base():
    """复制 app 自测时，在导入基座模块之前明确跳过基座专属回归。"""
    if not (ROOT / "tools" / "appbuild").is_dir():
        import pytest

        pytest.skip("缺少基座 tools/appbuild，构建器及 launcher 回归不适用", allow_module_level=True)
