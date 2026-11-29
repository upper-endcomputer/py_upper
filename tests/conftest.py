"""共享仓库路径；不读取构建配置，应用源码固定为根 app/src。"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for path in (ROOT, ROOT / "tools", ROOT / "app" / "src"):
    sys.path.insert(0, str(path))
