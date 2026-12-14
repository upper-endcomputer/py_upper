#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :fs.py
@时间    :2026/09/30 17:38:35
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :复制文件、计算摘要、清理退役目录并提供工作区互斥锁。
'''

from __future__ import annotations

from contextlib import contextmanager
import errno
import hashlib
import itertools
import os
import shutil
import stat
import time
import tempfile
from pathlib import Path


EXECUTE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH


# Windows refuses to rename or delete a directory tree while any handle inside
# it is open, and it reports that refusal as a bare "access denied" on the tree
# itself. The holders may be short-lived -- the packaged application
# the developer is still closing after an earlier ``--run``, an editor or
# indexer that resolved and executed ``dist/**/python``, an antivirus scan of a
# freshly written payload -- so a tree that cannot be retired yet is a retry,
# not a verdict. ``winerror`` is the only place that distinction lives: POSIX
# reports a genuinely undeletable tree with the same ``EACCES``.
_BUSY_WINERRORS = frozenset({5, 32, 33})  # access denied, sharing violation, lock violation
_BUSY_ATTEMPTS = None
_BUSY_DELAY = 0.25


def _busy(exc: OSError) -> bool:
    """判断异常是否属于 Windows 文件占用错误；不把普通 POSIX 权限错误当成可重试占用。"""
    return getattr(exc, "winerror", None) in _BUSY_WINERRORS


def _housekeeping(step, *, path: Path) -> None:
    """执行文件操作；只对占用错误等待重试，默认不设次数上限；显式限额耗尽时保留详细错误。

    Failing outright is what a real permission problem deserves, but this
    failure is indistinguishable from it at the call site: Windows answers
    "access denied" whether the file is unreadable or merely open elsewhere.
    Retrying the short-lived holders covers the common case; the attempt count
    can be explicitly set by the caller; and the message names
    the only things the user can actually act on.
    """
    for attempt in itertools.count(1):
        try:
            step()
            return
        except OSError as exc:
            if not _busy(exc):
                raise
            if _BUSY_ATTEMPTS is not None and attempt == _BUSY_ATTEMPTS:
                raise RuntimeError(
                    f"{path}: Windows still reports this tree in use after {_BUSY_ATTEMPTS} "
                    f"attempts (WinError {exc.winerror}). Another process holds it: close the "
                    "packaged application if it is still running from an earlier build, and "
                    "check for an editor, indexer, or antivirus scan that is reading or "
                    "executing the tree, then run the build again."
                ) from exc
            time.sleep(_BUSY_DELAY)


def _move_published_tree(source: Path, destination: Path) -> None:
    """优先 rename；跨文件系统先复制到目标同盘目录，源由调用者清理。"""
    try:
        os.replace(source, destination)
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
        # 在交付目录同盘准备完整副本；源由调用者清理。
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".copy-") as work:
            staged = Path(work) / "payload"
            if source.is_dir():
                shutil.copytree(source, staged, symlinks=True)
            else:
                shutil.copy2(source, staged)
            os.replace(staged, destination)


def publish_paths(*artifacts: tuple[Path, Path]) -> None:
    """成组发布应用及附属产物；任一替换失败时按相反顺序恢复旧版。"""
    destinations = [dest.resolve() for _, dest in artifacts]
    for candidate, dest in artifacts:
        if not candidate.exists() or candidate.is_symlink():
            raise RuntimeError(f"Missing candidate: {candidate}")
        if dest.is_symlink() or (dest.exists() and dest.is_dir() != candidate.is_dir()):
            raise RuntimeError(f"Incompatible destination: {dest}")
        if destinations.count(dest.resolve()) > 1 or any(p in dest.resolve().parents for p in destinations):
            raise RuntimeError(f"Overlapping destinations: {dest}")

    backups = []
    promoted = []
    try:
        for candidate, dest in artifacts:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                work = Path(tempfile.mkdtemp(dir=dest.parent, prefix=".previous-"))
                previous = work / "payload"
                try:
                    _housekeeping(lambda: os.replace(dest, previous), path=dest)
                except BaseException:
                    work.rmdir()
                    raise
                backups.append((previous, dest))
            _move_published_tree(candidate, dest)
            promoted.append(dest)
    except BaseException:
        for dest in reversed(promoted):
            if dest.is_dir():
                _housekeeping(lambda: shutil.rmtree(dest), path=dest)
            else:
                _housekeeping(dest.unlink, path=dest)
        for previous, dest in reversed(backups):
            _housekeeping(lambda: os.replace(previous, dest), path=dest)
            previous.parent.rmdir()
        raise
    for previous, _ in backups:
        _housekeeping(lambda: shutil.rmtree(previous.parent), path=previous.parent)


def _replace_destination_link(destination: Path, replace: bool) -> None:
    """覆盖目标链接本身而非其指向内容；断链也属于已有条目。"""
    if not destination.is_symlink():
        return
    if not replace:
        raise RuntimeError(f"File collision: {destination}")
    destination.unlink()


def copy_file_contents(source: Path, destination: Path, *, replace: bool = True) -> None:
    """复制文件内容并补齐可执行位；replace=False 时拒绝覆盖，不复制来源的限制性权限。"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    _replace_destination_link(destination, replace)
    if destination.exists() and not replace:
        raise RuntimeError(f"File collision: {destination}")
    shutil.copyfile(source, destination)
    # Executable status is functional, not disposable metadata: a copied
    # interpreter or tool must stay runnable. Only execute bits are added;
    # restrictive source modes are never replayed, which is what made macOS
    # reject package-time chmod() calls.
    if source.stat().st_mode & EXECUTE_BITS:
        make_executable(destination)


def copy_tree_contents(source: Path, destination: Path, *, replace: bool = True, ignore=None) -> None:
    """递归复制目录内容、符号链接和执行位；不重放来源元数据，冲突按 replace 策略处理。"""
    source = Path(source)
    destination = Path(destination)
    if not source.is_dir():
        raise RuntimeError(f"Copy source directory does not exist: {source}")
    _replace_destination_link(destination, replace)
    destination.mkdir(parents=True, exist_ok=True)
    with os.scandir(source) as scan:
        entries = list(scan)
    ignored = set(ignore(source, [entry.name for entry in entries])) if ignore else set()
    for entry in entries:
        if entry.name in ignored:
            continue
        src = Path(entry.path)
        dst = destination / entry.name
        if entry.is_symlink():
            if dst.exists() or dst.is_symlink():
                if not replace:
                    raise RuntimeError(f"File collision: {dst}")
                if dst.is_dir() and not dst.is_symlink():
                    shutil.rmtree(dst)
                else:
                    dst.unlink()
            os.symlink(os.readlink(src), dst, target_is_directory=entry.is_dir())
        elif entry.is_dir(follow_symlinks=False):
            if dst.exists() and not dst.is_dir():
                if not replace:
                    raise RuntimeError(f"File collision: {dst}")
                dst.unlink()
                dst.mkdir(parents=True, exist_ok=True)
            copy_tree_contents(src, dst, replace=replace, ignore=ignore)
        elif entry.is_file(follow_symlinks=False):
            copy_file_contents(src, dst, replace=replace)


def copy_optional_tree(source: Path, destination: Path, *, replace: bool = True) -> None:
    """可选资源目录存在时复制；缺失时返回，适用于没有资源目录的应用。"""
    if Path(source).is_dir():
        copy_tree_contents(source, destination, replace=replace)


def retire_tree(path: Path, *, trash: Path) -> None:
    """把目录移入退役位置再清理；Windows 文件占用时等待重试。

    Recursive deletion of a live tree races with every writer inside it: a
    writer recreates an entry between the directory scan and the final rmdir, so
    the removal fails with ENOENT on the entry it just deleted or ENOTEMPTY on
    the directory it cannot empty. Renaming the tree away first takes it out of
    the only name those writers know; the ones that lose the race write into a
    path that no longer exists and give up, and the recursive delete that
    follows sees a tree nothing else can reach. ``trash`` must be on the same
    filesystem as ``path`` for the rename to stay atomic.

    A writer that already holds an open handle takes the rename itself away
    instead of the delete that follows, which Windows reports exactly like a
    permissions problem. Those holders are transient, so each step waits for
    them out before the build gives up with a message about what is holding the
    tree (see ``_housekeeping``).
    """
    if not path.exists():
        return
    if not path.is_dir() or path.is_symlink():
        raise RuntimeError(f"Not a directory tree: {path}")
    trash.mkdir(parents=True, exist_ok=True)
    retired = trash / f"{path.name}.{os.getpid()}"
    if retired.exists():
        _housekeeping(lambda: shutil.rmtree(retired), path=retired)
    _housekeeping(lambda: os.replace(path, retired), path=path)
    _housekeeping(lambda: shutil.rmtree(retired), path=path)


def make_executable(path: Path) -> None:
    """为现有权限添加执行位；不修改其他访问权限。"""
    mode = stat.S_IMODE(path.stat().st_mode)
    path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def sha256(path: Path) -> str:
    """按 1 MiB 分块计算文件 SHA-256，返回十六进制字符串；文件读取错误原样传播。"""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# 锁由 OS 持有而非 PID 文本判断；进程崩溃后无需清理“陈旧 PID”才能恢复构建。
@contextmanager
def workspace_lock(root: Path):
    """持有工作区独占文件锁直到退出上下文；冲突抛出 RuntimeError，异常退出也释放句柄。"""
    # 锁放在独立临时目录，clean 删除构建根时不能删除仍持有的锁。
    directory = Path(tempfile.gettempdir()) / 'py_upper-locks'
    directory.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(str(root.resolve()).encode()).hexdigest()
    with (directory / (key + '.lock')).open('a+b') as stream:
        stream.seek(0)
        stream.write(b'0')
        stream.flush()
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError('Another build is using this workspace') from exc
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == 'nt':
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def unlink_missing(path: Path) -> None:
    """删除可选文件，只忽略不存在错误，兼容旧解释器的 pathlib。"""
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def _stamp_path(artifact: Path) -> Path:
    """返回产物旁记录输入摘要的 stamp 文件路径。"""
    return artifact.with_name(artifact.name + ".stamp")


def _is_current(artifact: Path, key: str) -> bool:
    """仅在产物及 stamp 均存在且输入摘要一致时命中缓存。

    True when ``artifact`` was produced by exactly the inputs in ``key``."""
    if not artifact.is_file():
        return False
    stamp = _stamp_path(artifact)
    if not stamp.is_file():
        return False
    try:
        return stamp.read_text(encoding="utf-8").strip() == key
    except OSError:
        return False


def _mark_current(artifact: Path, key: str) -> None:
    """记录成功产物对应的输入摘要；只能在确认输出存在后调用。"""
    _stamp_path(artifact).write_text(key + "\n", encoding="utf-8")
