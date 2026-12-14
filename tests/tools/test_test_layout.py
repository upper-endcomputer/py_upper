#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_test_layout.py
@时间    :2026/11/29 08:57:07
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :测试磁盘归属与真实 pytest 收集集合，防止静默漏测或重复收集。
'''

from pathlib import Path
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_disk_modules_match_real_collection():
    """以 Git 未忽略的工作树文件为范围，包含新增未跟踪测试，不扫描构建缓存。"""
    paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT, text=True).splitlines()
    disk = {p for p in paths if (Path(p).match('test_*.py') or Path(p).match('*_test.py')) and (ROOT / p).exists()}
    assert disk
    misplaced = sorted(p for p in disk if not p.startswith('tests/'))
    assert not misplaced, f'Project tests must live under tests/: {misplaced}'
    assert not (ROOT / 'app/tests').exists()
    assert not (ROOT / 'app/pytest.ini').exists()
    result = subprocess.run([sys.executable, '-m', 'pytest', 'tests', '--rootdir=' + str(ROOT), '--collect-only', '-q'], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stdout + result.stderr
    nodes = [line.strip() for line in result.stdout.splitlines() if '::test_' in line]
    assert len(nodes) == len(set(nodes)), 'duplicate node ids'
    collected = {line.split('::', 1)[0] for line in nodes}
    assert collected == disk, (disk - collected, collected - disk)


@pytest.mark.parametrize('damage', [None, 'missing', 'tampered'])
def test_ci_aggregate_hashes_real_release_payloads(tmp_path, monkeypatch, damage):
    """运行 workflow 原始汇总代码，证明七目标与安装包实体验证不会被清单替代。"""
    import hashlib
    import json
    import textwrap
    import pytest

    workflow = (ROOT / '.github/workflows/validate.yml').read_text(encoding='utf-8')
    block = workflow.split('      - name: Build aggregate release manifest\n', 1)[1]
    code = textwrap.dedent(block.split("          python - <<'PY'\n", 1)[1].split('          PY\n', 1)[0])
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'app').mkdir()
    (tmp_path / 'app/pyproject.toml').write_text('[project]\nversion = "1.0"\n')
    targets = ['linux-arm64', 'linux-x86_64', 'macos-arm64', 'macos-x86_64',
               'windows-arm64', 'windows-x86', 'windows-x86_64']
    for target in targets:
        directory = tmp_path / 'collected' / ('py-upper-' + target)
        directory.mkdir(parents=True)
        (directory / 'launcher').write_bytes(target.encode())
    release = tmp_path / 'collected/py-upper-linux-arm64/releases/linux-arm64'
    release.mkdir(parents=True)
    entries = []
    for name in ['Upper.tar.gz', 'Upper.deb']:
        payload = name.encode()
        (release / name).write_bytes(payload)
        entries.append(dict(path=name, size=len(payload), sha256=hashlib.sha256(payload).hexdigest()))
    (release / 'release-manifest.json').write_text(json.dumps(dict(files=entries)))
    if damage == 'missing':
        (release / 'Upper.deb').unlink()
    elif damage == 'tampered':
        (release / 'Upper.deb').write_bytes(b'X' * len(b'Upper.deb'))
    if damage:
        with pytest.raises(AssertionError):
            exec(compile(code, 'workflow-aggregate', 'exec'), {})
        return
    exec(compile(code, 'workflow-aggregate', 'exec'), {})
    result = json.loads((tmp_path / 'collected/release-manifest.json').read_text())
    assert len(result['targets']) == 7
    arm = next(t for t in result['targets'] if t['target'] == 'linux-arm64')
    for entry in entries:
        assert dict(entry, path='releases/linux-arm64/' + entry['path']) in arm['files']


@pytest.mark.parametrize('full,failed', [(False, None), (True, None), (False, 'build-tool-compat'), (True, 'native-integration'), (True, 'aggregate-artifacts')])
def test_ci_required_gate_rejects_missing_validation(monkeypatch, full, failed):
    """执行统一门禁原码，快速/完整模式均不能将失败依赖洗成成功。"""
    import json
    import textwrap
    workflow = (ROOT / '.github/workflows/validate.yml').read_text(encoding='utf-8')
    block = workflow.split('      - name: Enforce selected validation contract\n', 1)[1]
    code = textwrap.dedent(block.split('        run: |\n', 1)[1])
    results = {name: {'result': 'success'} for name in ('scope', 'build-tool-compat')}
    results['scope']['outputs'] = {'full': str(full).lower()}
    for name in ('native-integration', 'aggregate-artifacts'):
        results[name] = {'result': 'success' if full else 'skipped'}
    if failed:
        results[failed]['result'] = 'failure'
    monkeypatch.setenv('RESULTS', json.dumps(results))
    if failed or not full:
        with pytest.raises(AssertionError):
            exec(compile(code, 'required-gate', 'exec'), {})
    else:
        exec(compile(code, 'required-gate', 'exec'), {})


def test_ci_caches_only_download_inputs_and_runs_cross_version_e2e():
    """验证下载缓存与目标隔离，3.10 宿主显式选用独立 E2E 目标。"""
    import yaml
    jobs = yaml.safe_load((ROOT / '.github/workflows/validate.yml').read_text(encoding='utf-8'))['jobs']
    native = jobs['native-integration']['steps']
    cache = next(step['with'] for step in native if step.get('uses', '').startswith('actions/cache@'))
    paths = cache['path'].splitlines()
    assert '.cache/pip' in paths
    assert all(p == '.cache/pip' or p.endswith(('*.tar.gz', '*.tar.zst', '*.zip')) for p in paths)
    for key in ('key', 'restore-keys'):
        assert 'matrix.target' in cache[key] and 'needs.scope.outputs.runtime' in cache[key]
    steps = jobs['build-tool-compat']['steps']
    probe = next(step for step in steps if step.get('id') == 'e2e-target')
    run = next(step for step in steps if 'BUILDER_E2E_PYTHON' in step.get('env', {}))
    assert probe['if'] == run['if'] == "matrix.python-version == '3.10'"
    assert probe['with']['python-version'] == '3.11'
    assert 'steps.e2e-target.outputs.python-path' in run['env']['BUILDER_E2E_PYTHON']
