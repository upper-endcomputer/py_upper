#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_input_lock_toolchain.py
@时间    :2026/11/29 16:13:45
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :输入漂移与离线工具链拒绝回归；真实编译测试继续由原有模块执行。
'''

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from builder import input_lock as lock, toolchain, fs
from builder.config import Target


@pytest.fixture
def locked_inputs(tmp_path, monkeypatch):
    target = Target('linux', 'arm64', 'aarch64-linux-gnu')
    runtime = tmp_path / 'runtime'
    sdk = tmp_path / 'sdk'
    wheels = tmp_path / 'wheels'
    for p in (runtime, sdk, wheels):
        p.mkdir()
    (wheels / 'demo-1.0-py3-none-any.whl').write_bytes(b'original')
    marker = dict(tag='v1', asset='python.tar.gz', sha256='a' * 64,
                  url='https://example.invalid/python', python='3.13.5', target=target.key)
    (runtime / '.builder-runtime.json').write_text(json.dumps(marker))
    (sdk / '.builder-sdk.json').write_text(json.dumps(marker))
    monkeypatch.setattr(lock, "lock_path", lambda: tmp_path / 'lock.json')
    monkeypatch.setattr(lock, 'runtime_spec', lambda t: SimpleNamespace(root=runtime, sdk_root=sdk))
    monkeypatch.setattr(lock, 'python_version', lambda: '3.13.5')
    monkeypatch.setattr(lock, 'runtime_provider', lambda: 'pbs')
    monkeypatch.setattr(lock, 'pbs_release', lambda: '')
    monkeypatch.setattr(lock, 'load_app_config', lambda: {'project': {'name': 'test'}})
    monkeypatch.setattr(lock, 'read_manifest', lambda p: {'format': 1})
    monkeypatch.setattr(lock, 'dependency_specs', lambda: ['demo'])
    monkeypatch.setattr(lock, 'wheel_dir', lambda t: wheels)
    lock.write_lock(target)
    return target, runtime, sdk, wheels


def test_lock_roundtrip_preserves_other_target(locked_inputs):
    target, _, _, wheelhouse = locked_inputs
    data = json.loads(lock.lock_path().read_text())
    data['targets']['other'] = {'test': True}
    lock.lock_path().write_text(json.dumps(data))
    lock.write_lock(target)
    assert 'other' in json.loads(lock.lock_path().read_text())['targets']
    lock.verify_locked_runtime(target)
    lock.verify_locked_wheels(wheelhouse, lock.locked_wheel_records(target))


@pytest.mark.parametrize('field,value,message', [
    ('format', 0, 'Unsupported lock format'),
    ('python', '0', 'Python/runtime'),
    ('targets', {}, 'not present'),
])
def test_lock_rejects_contract_drift(locked_inputs, field, value, message):
    target, _, _, _ = locked_inputs
    data = json.loads(lock.lock_path().read_text()); data[field] = value
    lock.lock_path().write_text(json.dumps(data))
    with pytest.raises(RuntimeError, match=message):
        lock.verify_locked_runtime(target)


@pytest.mark.parametrize('change,message', [('runtime', 'runtime mismatch'), ('sdk', 'cached PBS sdk'), ('requirements', 'requirements'), ('manifest', 'manifest checksum')])
def test_lock_rejects_runtime_drift(locked_inputs, monkeypatch, change, message):
    target, runtime, sdk, _ = locked_inputs
    if change == 'runtime': (runtime / '.builder-runtime.json').write_text('{"tag":"v2"}')
    elif change == 'sdk': (sdk / '.builder-sdk.json').unlink()
    elif change == 'requirements': monkeypatch.setattr(lock, 'dependency_specs', lambda: ['other'])
    else: monkeypatch.setattr(lock, 'read_manifest', lambda p: {'format': 2})
    with pytest.raises(RuntimeError, match=message): lock.verify_locked_runtime(target)


@pytest.mark.parametrize("missing, message", [(False, "checksum"), (True, "wheel set")])
def test_lock_rejects_wheel_drift(locked_inputs, missing, message):
    """文件集合和内容都需与锁定记录一致。"""
    target, _, _, wheelhouse = locked_inputs
    wheel = next(wheelhouse.glob("*.whl"))
    if missing:
        wheel.unlink()
    else:
        wheel.write_bytes(b"changed")
    with pytest.raises(RuntimeError, match=message):
        lock.verify_locked_wheels(wheelhouse, lock.locked_wheel_records(target))


def test_workspace_lock_rejects_contention_and_releases(tmp_path):
    with fs.workspace_lock(tmp_path):
        with pytest.raises(RuntimeError, match='Another build'):
            with fs.workspace_lock(tmp_path): pass
    with fs.workspace_lock(tmp_path): pass


def test_busy_file_wait_retries_then_succeeds(tmp_path, monkeypatch):
    calls = []; waits = []
    error = OSError('busy'); error.winerror = 32
    monkeypatch.setattr(fs, '_busy', lambda e: e is error)
    monkeypatch.setattr(fs.time, 'sleep', waits.append)
    def step():
        calls.append(1)
        if len(calls) < 3: raise error
    fs._housekeeping(step, path=tmp_path)
    assert len(calls) == 3 and len(waits) == 2


@pytest.mark.parametrize('target_os,host,message', [('windows','Linux','Windows/MSVC'), ('macos','Linux','macOS build host'), ('linux','Darwin','Linux build host')])
def test_toolchain_rejects_cross_host(monkeypatch, target_os, host, message):
    monkeypatch.setattr(toolchain.platform, 'system', lambda: host)
    monkeypatch.delenv('BUILDER_WINDOWS_TOOLCHAIN', raising=False)
    with pytest.raises(RuntimeError, match=message): toolchain.resolve_toolchain(Target(target_os,'arm64','unused'))


@pytest.mark.parametrize('arch,available', [('arm64',True), ('x86_64',True), ('arm64',False)])
def test_linux_offline_selection_and_missing_compiler(monkeypatch, arch, available):
    monkeypatch.setattr(toolchain.platform, 'system', lambda: 'Linux')
    monkeypatch.setattr(toolchain, '_host_arch', lambda: 'arm64')
    monkeypatch.setattr(toolchain.shutil, 'which', lambda n: '/offline/'+n if available else None)
    monkeypatch.setattr(toolchain, 'http_json', lambda *a: pytest.fail('must stay offline'))
    target = Target('linux',arch,'unused')
    if not available:
        with pytest.raises(RuntimeError, match='compiler is unavailable'): toolchain.resolve_toolchain(target)
    else:
        tc = toolchain.resolve_toolchain(target)
        assert tc.compiler == '/offline/'+('gcc' if arch=='arm64' else 'x86_64-linux-gnu-gcc')
        assert tc.env['CC'] == tc.compiler


@pytest.mark.parametrize('digest', ['', None, 'bad'])
def test_locked_wheel_requires_digest(locked_inputs, digest):
    """缺失或格式错误的摘要不能使锁校验静默跳过。"""
    target, _, _, _ = locked_inputs
    data = json.loads(lock.lock_path().read_text())
    data['targets'][target.key]['wheels'][0]['sha256'] = digest
    lock.lock_path().write_text(json.dumps(data))
    with pytest.raises(RuntimeError, match='checksum'):
        lock.locked_wheel_records(target)


def test_locked_resolution_ignores_conflicting_manifest(locked_inputs, monkeypatch):
    """manifest 不能覆盖 lock，即使其摘要与篡改后的 wheel 一致。"""
    from builder import wheels as resolver
    from builder.config import BuildContext, use_context
    target, runtime, _, wheelhouse = locked_inputs
    (wheelhouse / 'demo-1.0-py3-none-any.whl').write_bytes(b'tampered')
    (wheelhouse / 'manifest.json').write_text(json.dumps({'wheels': [{'file': 'demo-1.0-py3-none-any.whl', 'sha256': fs.sha256(wheelhouse / 'demo-1.0-py3-none-any.whl')}]}))
    monkeypatch.setattr(resolver, 'wheel_dir', lambda target: wheelhouse)
    with use_context(BuildContext(runtime.parent, runtime.parent / 'build', locked=True)):
        with pytest.raises(RuntimeError, match='checksum'):
            resolver.resolve_wheels(target)


@pytest.mark.parametrize("wheel_state", ["cached", "missing", "bad-download"])
def test_locked_build_hashes_each_wheel_once(locked_inputs, tmp_path, monkeypatch, wheel_state):
    """锁定入口复用摘要，下载校验失败时保留原 wheel 目录。"""
    import build
    from builder import wheels
    from builder.config import BuildContext, app_dir, use_context

    target, runtime, sdk, wheelhouse = locked_inputs
    wheel = next(wheelhouse.glob("*.whl"))
    expected = lock.wheel_records(wheelhouse)
    if wheel_state != "cached":
        wheel.unlink()
    old_wheel = wheelhouse / "previous.whl"
    if wheel_state == "bad-download":
        old_wheel.write_bytes(b"previous wheel")

    def download(cmd, *, cwd):
        assert wheel_state != "cached"
        candidate = Path(cmd[cmd.index("--dest") + 1])
        data = b"wrong wheel" if wheel_state == "bad-download" else b"original"
        (candidate / wheel.name).write_bytes(data)

    reads = []
    open_path = Path.open

    def track_open(path, mode="r", *args, **kwargs):
        if mode == "rb" and path.name == wheel.name:
            reads.append(path)
        return open_path(path, mode, *args, **kwargs)

    class ReachedPackaging(Exception):
        pass

    def start_package(*args, records, **kwargs):
        assert wheel_state != "bad-download"
        assert records == expected
        assert wheel.is_file()
        raise ReachedPackaging

    monkeypatch.setattr(Path, "open", track_open)
    monkeypatch.setattr(wheels, "wheel_dir", lambda _: wheelhouse)
    monkeypatch.setattr(wheels, "_run", download)
    monkeypatch.setattr(build, "validate_target", lambda _: target)
    monkeypatch.setattr(build, "ensure_sdk", lambda _: sdk)
    monkeypatch.setattr(build, "ensure_runtime", lambda _: runtime)
    monkeypatch.setattr(build, "build_python_package", start_package)
    monkeypatch.setenv("BUILDER_TRACEBACK", "1")
    context = BuildContext(app_dir(), tmp_path / "build", locked=True)
    with use_context(context):
        args = build._parse_args(["--locked", "--target", target.key])
        if wheel_state == "bad-download":
            with pytest.raises(RuntimeError, match="checksum"):
                build._main(args)
            assert list(wheelhouse.iterdir()) == [old_wheel]
        else:
            with pytest.raises(ReachedPackaging):
                build._main(args)
    assert len(reads) == 1


@pytest.mark.parametrize("value", [None, ""])
@pytest.mark.parametrize("field", ["runtime_manifest_sha256", "runtime", "sdk", "sdk.sha256"])
def test_incomplete_lock_fails_closed(locked_inputs, field, value):
    """锁字段缺失或为空时中止构建。"""
    target, *_ = locked_inputs
    path = lock.lock_path()
    data = json.loads(path.read_text())
    record = data["targets"][target.key]
    if "." in field:
        parent, field = field.split(".")
        record = record[parent]
    if value is None:
        del record[field]
    else:
        record[field] = value
    path.write_text(json.dumps(data))
    with pytest.raises(RuntimeError, match="checksum|PBS"):
        lock.verify_locked_runtime(target)
