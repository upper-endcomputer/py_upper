"""测试磁盘归属与真实 pytest 收集集合，防止静默漏测或重复收集。"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def test_disk_modules_match_real_collection():
    """以 Git 未忽略的工作树文件为范围，包含新增未跟踪测试，不扫描构建缓存。"""
    paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT, text=True).splitlines()
    disk = {p for p in paths if Path(p).name.startswith('test_') and p.endswith('.py') and (ROOT / p).exists()}
    assert disk
    assert all(Path(p).parent.as_posix() in ('tests/app', 'tests/tools', 'tests/tools/launcher') for p in disk)
    for directory in ('app/src', 'tools', 'launcher'):
        assert not list((ROOT / directory).rglob('test_*.py')), directory
    assert not (ROOT / 'app/tests').exists()
    assert not (ROOT / 'app/pytest.ini').exists()
    result = subprocess.run([sys.executable, '-m', 'pytest', '--collect-only', '-q'], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    nodes = [line.strip() for line in result.stdout.splitlines() if '::test_' in line]
    assert len(nodes) == len(set(nodes)), 'duplicate node ids'
    collected = {line.split('::', 1)[0] for line in nodes}
    assert collected == disk, (disk - collected, collected - disk)
