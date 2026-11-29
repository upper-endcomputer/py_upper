# 中文维护说明：验证应用边界及测试归属，保持应用与构建器导入隔离。
"""Base tests import the build tool independently of the example application."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
