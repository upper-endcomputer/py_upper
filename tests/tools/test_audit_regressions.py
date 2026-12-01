# 中文维护说明：验证既有审查问题的回归边界；失败时先检查 fixture 与平台前提，不能通过删除断言掩盖回归。
# 维护索引：docs/FILE_MAINTENANCE_INDEX.md
# 注释规范：docs/COMMENTING_GUIDE.md；修改行为时同步更新边界回归。
"""Behavioral regressions found during the engineering audit."""


import io
import math
import os
import tarfile
from urllib.error import HTTPError

import pytest

from builder import net
import builder.package as package
from builder.runtime import safe_extract








@pytest.mark.parametrize('header', ['-1', 'NaN', 'Infinity'])
def test_retry_after_always_produces_a_finite_nonnegative_delay(header):
    """验证非法 Retry-After 不会产生负数、无穷大或 NaN 等待时间。"""
    error = HTTPError('https://example.invalid', 429, 'busy', {'Retry-After': header}, None)
    delay = net._retry_delay(error, 1)
    assert math.isfinite(delay) and 0 <= delay
    assert delay == 2.0


@pytest.mark.parametrize('header,expected', [('0', 0.0), ('3', 3.0), ('100', 100.0)])
def test_valid_retry_after_is_respected_without_policy_cap(header, expected):
    """验证合法服务端等待时间原样采用，不受项目数值上限截断。"""
    error = HTTPError('https://example.invalid', 429, 'busy', {'Retry-After': header}, None)
    assert net._retry_delay(error, 1) == expected


@pytest.mark.parametrize('fail_promotion', [False, True])
def test_publish_preserves_previous_bundle_until_promotion(tmp_path, monkeypatch, fail_promotion):
    """验证候选产物提升成功前保留上一份可用产物。"""
    assembly = tmp_path / 'build' / 'publish'
    source = assembly / 'App'
    destination = tmp_path / 'dist' / 'App'
    source.mkdir(parents=True)
    destination.mkdir(parents=True)
    (source / 'version').write_text('new', encoding='utf-8')
    (destination / 'version').write_text('old', encoding='utf-8')
    monkeypatch.setattr(package, "build_dir", lambda: tmp_path / 'build')
    replace = package.os.replace

    def promote(src, dst):
        """在提升动作中检查旧产物仍存在，再执行实际替换。"""
        if src == source and fail_promotion:
            raise OSError('injected promotion failure')
        replace(src, dst)

    monkeypatch.setattr(package.os, 'replace', promote)
    if fail_promotion:
        with pytest.raises(OSError, match='injected promotion failure'):
            package._publish(assembly, source, destination)
        assert (destination / 'version').read_text(encoding='utf-8') == 'old'
        assert (source / 'version').read_text(encoding='utf-8') == 'new'
    else:
        assert package._publish(assembly, source, destination) == destination
        assert (destination / 'version').read_text(encoding='utf-8') == 'new'
        assert not assembly.exists()


@pytest.mark.parametrize('kind', ['symlink', 'hardlink', 'parent'])
def test_runtime_archive_cannot_write_outside_destination(tmp_path, monkeypatch, kind):
    # Reproduce the pre-3.14 default even when tests run on newer Python.
    """验证恶意归档路径或链接无法写入解压目录外。"""
    if hasattr(tarfile, 'fully_trusted_filter'):
        monkeypatch.setattr(tarfile.TarFile, 'extraction_filter', staticmethod(tarfile.fully_trusted_filter))
    neighbor = tmp_path / 'neighbor'
    neighbor.mkdir()
    (neighbor / 'existing').write_bytes(b'old')
    archive = tmp_path / 'archive.tar.gz'
    with tarfile.open(archive, 'w:gz') as tf:
        if kind != 'parent':
            member = tarfile.TarInfo('link')
            member.type = tarfile.SYMTYPE if kind == 'symlink' else tarfile.LNKTYPE
            member.linkname = '../neighbor' if kind == 'symlink' else '../neighbor/existing'
            tf.addfile(member)
        member = tarfile.TarInfo('../neighbor/payload' if kind == 'parent' else 'link/payload' if kind == 'symlink' else 'link')
        member.size = 3
        tf.addfile(member, io.BytesIO(b'new'))
    with pytest.raises((tarfile.TarError, RuntimeError)):
        safe_extract(archive, tmp_path / 'extracted')
    assert not (neighbor / 'payload').exists()
    assert (neighbor / 'existing').read_bytes() == b'old'


@pytest.mark.skipif(not hasattr(tarfile, 'data_filter'), reason='Python lacks safe tar extraction')
def test_runtime_archive_preserves_safe_links_and_executable(tmp_path):
    """验证合法归档链接和可执行文件仍能正常解压。"""
    archive = tmp_path / 'archive.tar.gz'
    with tarfile.open(archive, 'w:gz') as tf:
        binary = tarfile.TarInfo('python/bin/python3')
        binary.size = 3
        binary.mode = 0o755
        tf.addfile(binary, io.BytesIO(b'bin'))
        link = tarfile.TarInfo('python/bin/python')
        link.type = tarfile.SYMTYPE
        link.linkname = 'python3'
        tf.addfile(link)
    dest = tmp_path / 'extracted'
    safe_extract(archive, dest)
    assert (dest / 'python/bin/python').read_bytes() == b'bin'
    if os.name == 'posix':
        assert (dest / 'python/bin/python3').stat().st_mode & 0o100


def test_runtime_archive_requires_safe_filter_support(tmp_path, monkeypatch):
    """验证缺少安全解压过滤能力时拒绝继续处理归档。"""
    monkeypatch.delattr(tarfile, 'data_filter', raising=False)
    with pytest.raises(RuntimeError, match='tarfile.data_filter'):
        safe_extract(tmp_path / 'unused.tar.gz', tmp_path / 'extracted')


def test_network_environment_has_no_policy_upper_bound(monkeypatch):
    """大于旧上限的操作者配置必须原样到达网络层，默认不设请求截止。"""
    monkeypatch.setenv('AUDIT_RETRIES', '1000')
    monkeypatch.setenv('AUDIT_TIMEOUT', '36000')
    assert net._env_int('AUDIT_RETRIES', 4) == 1000
    assert net._env_float('AUDIT_TIMEOUT', 45) == 36000
    assert net.DEFAULT_TIMEOUT is None and net.DEFAULT_RETRIES is None
