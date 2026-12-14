#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :build.py
@时间    :2026/09/30 14:12:55
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :解析构建命令，建立应用上下文并控制工作区互斥与交互启动。
'''

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

from builder.config import (
    ROOT, TARGETS, BuildContext, app_dir, build_dir, host_description, host_target,
    pbs_release, pbs_sdk_dir, python_version, require_local_python, runtime_provider,
    target_runtime_dir, use_context, validate_build_python_version, validate_build_root, validate_target,
)
from builder.diagnostics import redact
from builder.egg import COMPRESSIONS
from builder.egg_loader import BACKENDS
from builder.fs import workspace_lock
from builder.pipeline import build_and_publish, lock_inputs
from builder.toolchain import describe_toolchain
from builder.trim import PRESETS
from builder.verify import launcher_path, run_packaged_launcher, verify


def _run_app(out: Path, target) -> int:
    """启动已打包目标应用并返回退出码；缺少可执行文件时报错。"""
    executable = launcher_path(target, out)
    if not executable.exists():
        raise RuntimeError(f"Packaged executable missing: {executable}")
    result = run_packaged_launcher(executable, cwd=out)
    print("Application exit code:", result.returncode)
    return result.returncode


_BUILD_ROOT_MARKER = ".py-upper-build-root"


def _prepare_build_root(root: Path) -> None:
    """仅为空的专用目录写入所有权标记；已有缓存仍可继续用于构建。"""
    root.mkdir(parents=True, exist_ok=True)
    if not any(root.iterdir()):
        (root / _BUILD_ROOT_MARKER).write_text(str(root.resolve()), encoding="utf-8")


def _clean() -> int:
    """仅删除解析后的构建根，保留所有 dist 交付物。"""
    root = validate_build_root(build_dir())
    if root.exists():
        marker = root / _BUILD_ROOT_MARKER
        if (marker.is_symlink() or not marker.is_file()
                or marker.read_text(encoding="utf-8") != str(root)):
            raise RuntimeError(f"Unmanaged build root: {root}. Use a new empty build root or move the old cache aside.")
        shutil.rmtree(root)
    print("Cleaned build root:", root)
    return 0


def _doctor(target) -> int:
    """报告宿主、应用、runtime 和工具链状态；关键工具不可用返回非零。"""
    print("host:", host_description())
    print("app:", app_dir())
    print("target:", target.key, target.triple)
    print("target-python:", python_version())
    print("runtime-provider:", runtime_provider())
    print("PBS release:", pbs_release() or "auto")
    missing = []
    try:
        print("dev-python:", require_local_python())
    except Exception as exc:
        print("dev-python: UNAVAILABLE:", redact(exc))
        missing.append("dev-python")
    print("SDK:", pbs_sdk_dir(target))
    print("runtime:", target_runtime_dir(target))
    for tool in ("cmake", "ninja"):
        path = shutil.which(tool)
        print(f"{tool}:", path or "MISSING")
        if not path:
            missing.append(tool)
    try:
        print("toolchain:", describe_toolchain(target))
    except Exception as exc:
        print("toolchain: UNAVAILABLE:", redact(exc))
        missing.append("toolchain")
    # A build cannot start without these, so the diagnostic exits non-zero and
    # doubles as the toolchain gate in CI instead of a second, hand-rolled probe.
    if missing:
        print("doctor: FAILED, missing:", ", ".join(missing))
        return 1
    return 0


def main(argv=None) -> int:
    """先解析 CLI，再创建独立上下文；同进程可顺序构建多个应用。"""
    args = _parse_args(argv)
    return _execute(BuildContext.create(args.app, locked=args.locked), args)


def _execute(context, args):
    """在明确的上下文和互斥范围内执行构建阶段。"""
    try:
        with use_context(context):
            validate_build_root(build_dir())
            with workspace_lock(ROOT), workspace_lock(build_dir()):
                result = _main(args)
            if isinstance(result, Path):
                return _run_app(result, host_target())
            return result
    except subprocess.CalledProcessError as exc:
        if os.environ.get("BUILDER_TRACEBACK") == "1":
            raise
        command = " ".join(map(str, exc.cmd)) if isinstance(exc.cmd, (list, tuple)) else exc.cmd
        print(redact(f"ERROR: command failed with exit code {exc.returncode}: {command}"))
        return exc.returncode or 1
    except Exception as exc:
        print(redact(f"ERROR: {type(exc).__name__}: {exc}"))
        if os.environ.get("BUILDER_TRACEBACK") == "1":
            raise
        return 1


def _parse_args(argv=None):
    """参数解析不依赖应用配置，帮助始终可用。"""
    validate_build_python_version()
    parser = argparse.ArgumentParser(description="builder - standalone Python application builder")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--doctor", action="store_true")
    actions.add_argument("--run", dest="run_app", action="store_true")
    actions.add_argument("--verify", action="store_true")
    actions.add_argument("--lock", action="store_true")
    actions.add_argument("--release", action="store_true")
    actions.add_argument("--clean", action="store_true")
    parser.add_argument("--app", metavar="DIR",
                        help="application directory containing pyproject.toml and src/ "
                             "(default: <repo>/app; env BUILDER_APP_DIR)")
    parser.add_argument("--target", choices=list(TARGETS))
    parser.add_argument("--locked", action="store_true")
    parser.add_argument("--linux-format", action="append", choices=["TGZ", "DEB", "RPM"],
                        help="Linux release format; repeatable; default TGZ and DEB")
    parser.add_argument("--linux-deb-depends", help="explicit Debian Depends for cross/sysroot packaging; otherwise use dpkg-shlibdeps")
    parser.add_argument("--identity")
    parser.add_argument("--notary-profile")
    parser.add_argument("--trim-preset", choices=tuple(PRESETS), metavar="NAME",
                        help="add a named trim rule set for this build: " + ", ".join(PRESETS))
    parser.add_argument("--trim-site", action="append", default=[], metavar="GLOB",
                        help="remove paths from site-packages; repeatable (relative glob)")
    parser.add_argument("--trim-site-keep", action="append", default=[], metavar="GLOB",
                        help="never remove matching site-packages paths; repeatable")
    parser.add_argument("--trim-runtime", action="append", default=[], metavar="GLOB",
                        help="remove paths from the bundled runtime; repeatable")
    parser.add_argument("--trim-runtime-keep", action="append", default=[], metavar="GLOB",
                        help="never remove matching runtime paths; repeatable")
    egg_actions = parser.add_mutually_exclusive_group()
    egg_actions.add_argument("--egg", dest="egg", action="store_true", default=None,
                             help="pack application code into an encrypted bundle archive for this build")
    egg_actions.add_argument("--no-egg", dest="egg", action="store_false", default=None,
                             help="ship loose application files even when the project enables the egg")
    parser.add_argument("--egg-key", metavar="HEX",
                        help="override [tool.builder.egg].key_hex (at least 16 hex bytes)")
    parser.add_argument("--egg-backend", choices=BACKENDS, metavar="NAME",
                        help="egg extension loader: extract or memory")
    parser.add_argument("--egg-compression", choices=COMPRESSIONS, metavar="NAME",
                        help="egg archive compression: " + ", ".join(COMPRESSIONS))
    return parser.parse_args(argv)


def _main(args) -> int | Path:
    """执行已经解析的动作；配置上下文由调用者持有。"""

    target = validate_target(args.target)
    if args.doctor:
        return _doctor(target)
    if args.clean:
        return _clean()
    if args.verify:
        return verify(target)
    if args.run_app and target != host_target():
        raise RuntimeError(f"--run requires host target; host={host_target().key}, target={target.key}")
    _prepare_build_root(build_dir())
    if args.lock:
        print("Lock written:", lock_inputs(target))
        return 0
    return build_and_publish(target, args)


if __name__ == "__main__":
    raise SystemExit(main())
