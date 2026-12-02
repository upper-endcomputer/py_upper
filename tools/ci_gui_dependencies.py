#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :ci_gui_dependencies.py
@时间    :2026/11/29 13:32:12
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :在已构建目标解释器与裁剪后依赖中验证模板 Qt 与可选 qasync 事件循环。
'''

from __future__ import annotations

from builder.diagnostics import redact

import os
from pathlib import Path
import subprocess
import sys

from builder.config import build_dir, python_version, runtime_spec, target_runtime_dir, validate_target
from builder.runtime import sdk_info
from builder.verify import runtime_python, write_smoke_script


PROBE = '''
import asyncio
import json
import sys
from importlib.metadata import version
import PySide6
import shiboken6
from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

assert PySide6.__version__ == shiboken6.__version__ == version("PySide6") == version("shiboken6")
app = QApplication([])
loop = QEventLoop(app)
asyncio.set_event_loop(loop)
async def exercise():
    await asyncio.sleep(0)
    return "qasync-loop-ok"
with loop:
    assert loop.run_until_complete(exercise()) == "qasync-loop-ok"
print(json.dumps(dict(python=sys.version.split()[0], qt=PySide6.__version__,
                     shiboken=shiboken6.__version__, qasync="event-loop passed")))
'''


def main():
    """复用构建器的 egg loader，在真实目标环境运行不可跳过的依赖检查。"""
    target = validate_target(sys.argv[1])
    script = write_smoke_script(target, build_dir() / 'smoke' / target.key / 'gui-dependencies.py')
    script.write_text(script.read_text(encoding='utf-8') + '\nimport sys\nassert sys.version.split()[0] == ' + repr(python_version()) + '\n' + PROBE, encoding='utf-8')
    stage = build_dir() / 'staging' / target.key
    env = dict(os.environ, PYTHONPATH=str(stage / 'site-packages'),
               PYTHONHOME=str(target_runtime_dir(target)), PYTHONNOUSERSITE='1',
               PYTHONDONTWRITEBYTECODE='1', QT_QPA_PLATFORM='offscreen', QT_API='pyside6')
    executable = runtime_python(target)
    if target.os == 'windows' and runtime_spec(target).provider == 'pbs':
        executable = Path(sdk_info(target)['python_executable'])
        env.pop('PYTHONHOME', None)
    result = subprocess.run([str(executable), str(script)], env=env, cwd=stage,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    Path('gui-dependencies.log').write_text(result.stdout, encoding='utf-8')
    print(redact(result.stdout), flush=True)
    return result.returncode


if __name__ == '__main__':
    from builder.config import BuildContext, use_context
    with use_context(BuildContext.create()):
        raise SystemExit(main())
