"""在已构建目标解释器与裁剪后依赖中验证 Qt/qasync、串口回环和 BLE 导入。"""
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
import bleak
import serial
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
with serial.serial_for_url("loop://") as port:
    assert port.write(b"qt612") == 5
    assert port.read(5) == b"qt612"
assert callable(bleak.BleakScanner) and callable(bleak.BleakClient)
print(json.dumps(dict(python=sys.version.split()[0], qt=PySide6.__version__,
                     shiboken=shiboken6.__version__, qasync="event-loop passed",
                     pyserial="loopback passed", bleak="import/API passed; no radio tested")))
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
    raise SystemExit(main())
