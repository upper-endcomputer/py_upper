#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_cli_lock_help.py
@时间    :2026/11/28 22:46:36
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :帮助查询无需获取构建锁；已有构建不能阻止用户查看参数。
'''

import os
from pathlib import Path
import subprocess
import sys

from builder.fs import workspace_lock


def test_help_remains_available_while_build_is_locked():
    """持有真实工作区锁时，独立 CLI 进程仍返回帮助和零退出码。"""
    root = Path(__file__).resolve().parents[2]
    with workspace_lock(root):
        result = subprocess.run([sys.executable, 'tools/build.py', '--help'],
                                cwd=root, env=os.environ.copy(), capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert '--app' in result.stdout


def test_build_root_precedence(tmp_path, monkeypatch):
    """环境覆盖优先于 TMPDIR；相对路径按仓库根解析。"""
    from builder import config
    monkeypatch.delenv('BUILDER_BUILD_ROOT', raising=False)
    monkeypatch.delenv('TMPDIR', raising=False)
    default = Path('/tmp/py_upper-build')
    assert config.build_root() == (default if default.is_absolute() else config.ROOT / default)
    monkeypatch.setenv('TMPDIR', str(tmp_path))
    assert config.build_root() == tmp_path / 'py_upper-build'
    monkeypatch.setenv('BUILDER_BUILD_ROOT', 'local-cache')
    assert config.build_root() == config.ROOT / 'local-cache'
    monkeypatch.setenv('BUILDER_BUILD_ROOT', str(tmp_path / 'custom'))
    assert config.build_root() == tmp_path / 'custom'


def test_clean_preserves_dist_and_rejects_dangerous_roots(tmp_path, monkeypatch):
    """clean 删除缓存但不删除交付物；危险根和符号链接别名均拒绝。"""
    import pytest
    import build
    from builder import config
    repo = tmp_path / 'repo'
    dist = repo / 'dist'
    dist.mkdir(parents=True)
    sentinel = dist / 'keep'
    sentinel.write_text('delivery')
    monkeypatch.setattr(config, 'ROOT', repo)
    cache = tmp_path / 'cache'
    build._prepare_build_root(cache)
    (cache / 'artifact').write_text('temporary')
    monkeypatch.setattr(build, "build_dir", lambda: cache)
    assert build._clean() == 0
    assert not cache.exists()
    assert sentinel.read_text() == 'delivery'
    for path in (Path('/'), Path('/tmp'), Path('/usr'), repo, repo.parent, Path.home(), dist, dist / 'nested', repo / 'app/src', repo / 'launcher', repo / 'tools'):
        monkeypatch.setattr(build, "build_dir", lambda: path)
        with pytest.raises(RuntimeError, match='Unsafe build root'):
            build._clean()
    alias = tmp_path / 'alias'
    try:
        alias.symlink_to(dist, target_is_directory=True)
    except OSError:
        return  # Windows may not grant symlink privileges.
    monkeypatch.setattr(build, "build_dir", lambda: alias)
    with pytest.raises(RuntimeError, match='Unsafe build root'):
        build._clean()
    assert sentinel.read_text() == 'delivery'


def test_publish_across_filesystems(tmp_path, monkeypatch):
    """EXDEV 发布完整候选包，清理旧版本和候选树。"""
    import errno
    from builder import package
    assembly = tmp_path / 'cache' / 'publish'
    source = assembly / 'App'
    destination = tmp_path / 'dist' / 'App'
    source.mkdir(parents=True)
    destination.mkdir(parents=True)
    (source / 'version').write_text('new')
    (destination / 'version').write_text('old')
    original = os.replace
    def replace(src, dst):
        """仅模拟跨缓存与发布树的 rename 失败。"""
        if ('dist' in Path(src).parts) != ('dist' in Path(dst).parts):
            raise OSError(errno.EXDEV, 'cross-device link')
        return original(src, dst)
    monkeypatch.setattr(package.os, 'replace', replace)
    monkeypatch.setattr(package, "work_dir", lambda: tmp_path / 'cache')
    assert package._publish(assembly, source, destination) == destination
    assert (destination / 'version').read_text() == 'new'
    assert not assembly.exists()


def test_cross_device_copy_failure_restores_previous_release(tmp_path, monkeypatch):
    """跨设备复制失败不能覆盖旧交付物。"""
    import errno
    import shutil
    import pytest
    from builder import package
    assembly = tmp_path / 'cache' / 'publish'
    source = assembly / 'App'
    destination = tmp_path / 'dist' / 'App'
    source.mkdir(parents=True)
    destination.mkdir(parents=True)
    (source / 'version').write_text('new')
    (destination / 'version').write_text('old')
    original_replace = os.replace
    original_copy = shutil.copytree
    def replace(src, dst):
        """仅候选包的发布需要跨设备复制。"""
        if Path(src) == source:
            raise OSError(errno.EXDEV, 'cross-device link')
        return original_replace(src, dst)
    def copy(src, dst, **kwargs):
        """模拟写出部分新包后磁盘失败。"""
        if Path(src) == source:
            Path(dst).mkdir()
            (Path(dst) / 'partial').write_text('partial')
            raise shutil.Error('disk failure')
        return original_copy(src, dst, **kwargs)
    monkeypatch.setattr(package.os, 'replace', replace)
    monkeypatch.setattr(package.shutil, 'copytree', copy)
    with pytest.raises(shutil.Error, match='disk failure'):
        package._publish(assembly, source, destination)
    assert (destination / 'version').read_text() == 'old'
    assert not (destination / 'partial').exists()


def test_clean_external_app_and_unmanaged_existing_directory(tmp_path, monkeypatch):
    """真实 CLI 对外部应用、源码与未登记目录均保留原文件。"""
    import build
    application = tmp_path / "external"
    source = application / "src"
    source.mkdir(parents=True)
    (application / "pyproject.toml").write_text("[project]")
    unmanaged = tmp_path / "other"
    unmanaged.mkdir()
    for root in (application, source, unmanaged):
        sentinel = root / "keep"
        sentinel.write_text("source")
        monkeypatch.setenv("BUILDER_BUILD_ROOT", str(root))
        assert build.main(["--clean", "--app", str(application)]) == 1
        assert sentinel.read_text() == "source"


def test_run_releases_both_locks_and_returns_exit_status(tmp_path, monkeypatch):
    """用独立 doctor 进程检查交互等待期间两个锁都已释放。"""
    import build
    monkeypatch.setenv("BUILDER_BUILD_ROOT", str(tmp_path / "build"))
    monkeypatch.setattr(build, "_main", lambda args: tmp_path / "bundle")

    def run_app(out, target):
        result = subprocess.run([sys.executable, "tools/build.py", "--doctor"],
                                cwd=build.ROOT, capture_output=True, text=True)
        assert "target-python:" in result.stdout, result.stdout
        return 17

    monkeypatch.setattr(build, "_run_app", run_app)
    assert build.main(["--run"]) == 17



def test_cli_rejects_conflicting_action_syntax():
    """动作只有选项形式，旧位置参数与冲突动作均由解析器拒绝。"""
    import pytest
    import build
    for arguments in (['clean', '--doctor'], ['--clean', '--doctor']):
        with pytest.raises(SystemExit) as error:
            build._parse_args(arguments)
        assert error.value.code == 2
