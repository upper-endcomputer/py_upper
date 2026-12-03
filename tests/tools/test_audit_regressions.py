#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_audit_regressions.py
@时间    :2026/11/28 15:26:21
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证网络重试延迟、候选包发布回滚和运行时归档解包。
'''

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


@pytest.mark.skipif(os.name == 'nt', reason='symlink creation needs Windows developer mode')
@pytest.mark.parametrize('kind', ['file', 'directory', 'dangling', 'root'])
@pytest.mark.parametrize('replace', [False, True])
def test_copy_never_writes_through_destination_symlinks(tmp_path, kind, replace):
    """目标链接应按覆盖策略拒绝或替换，链接指向的外部内容始终保持不变。"""
    from builder.fs import copy_tree_contents

    source = tmp_path / 'source'
    destination = tmp_path / 'destination'
    outside = tmp_path / 'outside'
    source.mkdir()
    outside.mkdir()
    if kind in {'directory', 'root'}:
        (source / 'nested').mkdir()
        (source / 'nested' / 'new').write_text('new')
        (outside / 'data').write_text('old')
        if kind == 'root':
            destination.symlink_to(outside, target_is_directory=True)
        else:
            destination.mkdir()
            (destination / 'nested').symlink_to(outside, target_is_directory=True)
    else:
        destination.mkdir()
        (source / 'data').write_text('new')
        if kind == 'file':
            (outside / 'data').write_text('old')
        (destination / 'data').symlink_to(outside / 'data')
    before = {p.relative_to(outside): p.read_bytes() for p in outside.rglob('*') if p.is_file()}
    if replace:
        copy_tree_contents(source, destination, replace=True)
        result = destination / ('nested/new' if kind in {'directory', 'root'} else 'data')
        assert result.read_text() == 'new'
    else:
        with pytest.raises(RuntimeError, match='File collision'):
            copy_tree_contents(source, destination, replace=False)
    assert {p.relative_to(outside): p.read_bytes() for p in outside.rglob('*') if p.is_file()} == before
