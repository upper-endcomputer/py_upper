# 中文维护说明：复制应用负载验证独立 pytest，禁止基座源码隐式随副本进入。
# 维护索引：docs/FILE_MAINTENANCE_INDEX.md
# 注释规范：docs/COMMENTING_GUIDE.md；修改行为时同步更新边界回归。
"""在只有 app 的临时目录中运行测试，并检查确实执行了通过的应用用例。"""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


def main():
    """复制指定 app、打印 pytest 原始输出，拒绝收集错误和全跳过的假成功。"""
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', type=Path, default=root / 'app')
    args = parser.parse_args()
    temporary = root / '.tmp'
    temporary.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='app-selftest-', dir=temporary) as directory:
        app = Path(directory) / 'app'
        shutil.copytree(args.app, app, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache'))
        report = Path(directory) / 'results.xml'
        result = subprocess.run([sys.executable, '-m', 'pytest', '-q', '-rs',
                                 '--junitxml=' + str(report)], cwd=app)
        if result.returncode:
            return result.returncode
        cases = list(ET.parse(report).iter('testcase'))
        errors = sum(case.find('error') is not None for case in cases)
        failures = sum(case.find('failure') is not None for case in cases)
        skipped = sum(case.find('skipped') is not None for case in cases)
        passed = len(cases) - errors - failures - skipped
        print(f'app-only: passed={passed}, skipped={skipped}, errors={errors}, failures={failures}')
        return int(errors != 0 or failures != 0 or passed <= 0)


if __name__ == '__main__':
    raise SystemExit(main())
