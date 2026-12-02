#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :build.py
@时间    :2026/09/30 14:12:55
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :解析构建命令并协调候选包验证、签名与发布。构建写入使用工作区互斥。
'''

from __future__ import annotations

from builder.diagnostics import redact

import argparse
import json
import time
import tempfile
import os
import shutil
import subprocess
from pathlib import Path

from builder.config import (
    app_dir, ROOT, build_dir, DIST, TARGETS, app_name, host_description, host_target, pbs_release,
    pbs_sdk_dir, python_version, runtime_provider, target_runtime_dir,
    trim_policy, validate_build_python_version, validate_target, require_local_python,
)
from builder.egg import COMPRESSIONS, egg_config
from builder.input_lock import verify_lock, write_lock
from builder.package import _publish, build_launcher, package, write_release_manifest
from builder.application_build import build_python_package
from builder.runtime import ensure_runtime, ensure_sdk
from builder.release import sign_release
from builder.config import validate_build_root, BuildContext, use_context
from builder.verify import run_launcher_smoke, run_packaged_launcher, run_target_python_smoke
from builder.toolchain import describe_toolchain
from builder.wheels import resolve_wheel_records
from builder.trim import PRESETS
from builder.egg_loader import BACKENDS
from builder.verify import verify


def _run_app(out: Path, target) -> int:
    """启动已打包目标应用并返回退出码；缺少可执行文件时报错。"""
    name = app_name()
    executable = out / (f"{name}.exe" if target.os == "windows" else name)
    if target.os == "macos":
        executable = out / "Contents" / "MacOS" / name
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
    from builder.fs import workspace_lock
    try:
        with use_context(context):
            validate_build_root(build_dir())
            with workspace_lock(ROOT), workspace_lock(build_dir()):
                result = _main(args)
            if isinstance(result, Path):
                return _run_app(result, host_target())
            return result
    except (RuntimeError, OSError) as exc:
        if os.environ.get("BUILDER_TRACEBACK") == "1":
            raise
        print("ERROR:", redact(exc))
        return 1


def _parse_args(argv=None):
    """参数解析不依赖应用配置，帮助始终可用。"""
    validate_build_python_version()
    parser = argparse.ArgumentParser(description="builder - standalone Python application builder")
    parser.add_argument("command", nargs="?", choices=["doctor", "build", "run", "verify", "lock", "release", "clean"])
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
                        help="egg extension loader: auto, memory or extract")
    parser.add_argument("--egg-compression", choices=COMPRESSIONS, metavar="NAME",
                        help="egg archive compression: " + ", ".join(COMPRESSIONS))
    return parser.parse_args(argv)


def _main(args) -> int | Path:
    """执行已经解析的动作；配置上下文由调用者持有。"""

    action = args.command or "build"
    if args.doctor:
        action = "doctor"
    elif args.run_app:
        action = "run"
    elif args.verify:
        action = "verify"
    elif args.lock:
        action = "lock"
    elif args.release:
        action = "release"
    elif args.clean:
        action = "clean"

    target = validate_target(args.target)
    try:
        if action == "doctor":
            return _doctor(target)
        if action == "clean":
            return _clean()
        if action == "verify":
            return verify(target)
        _prepare_build_root(build_dir())
        if action == "lock":
            ensure_sdk(target)
            ensure_runtime(target)
            records = resolve_wheel_records(target)
            print("Lock written:", write_lock(target, records))
            return 0
        if action not in {"build", "run", "release"}:
            return 1
        if action == "run" and target != host_target():
            raise RuntimeError(f"--run requires host target; host={host_target().key}, target={target.key}")
        records = verify_lock(target) if args.locked else None

        trim = trim_policy(args.trim_preset).merge(
            site_packages=args.trim_site,
            site_packages_keep=args.trim_site_keep,
            runtime=args.trim_runtime,
            runtime_keep=args.trim_runtime_keep,
        )

        egg = egg_config(args.egg, args.egg_key, args.egg_backend, args.egg_compression)

        started = time.perf_counter()
        timings = {}
        def phase(name):
            """记录上一阶段耗时并推进计时起点，供本次构建诊断使用。"""
            nonlocal started
            now = time.perf_counter()
            timings[name] = round(now - started, 6)
            started = now
        print("[1/6] Runtime + SDK")
        ensure_sdk(target)
        ensure_runtime(target)
        phase("runtime-sdk")
        print("[2/6] Third-party dependencies")
        signing_identity = None
        if action == "release" and target.os == "macos":
            signing_identity = args.identity or os.environ.get("BUILDER_CODESIGN_IDENTITY")
            if not signing_identity:
                raise RuntimeError("macOS release requires --identity")
        build_python_package(target, trim, egg, signing_identity=signing_identity, records=records)
        phase("dependencies-cython")
        print("[3/6] Target launcher")
        launcher = build_launcher(target, egg)
        phase("launcher-build")
        print("[4/6] Package + native dependency closure")
        out = package(target, launcher, trim, publish=False)
        phase("assembly")
        print("[5/6] Static verification")
        if verify(target, out):
            return 1
        phase("static-verify")
        print("[6/6] Target runtime smoke")
        run_target_python_smoke(target)
        run_launcher_smoke(target, out / ("Contents/MacOS/" + app_name() if target.os == "macos" else (app_name() + ".exe" if target.os == "windows" else app_name())))

        phase("smoke")
        from builder.manifest import write_build_info
        write_build_info(out, target, {"egg": egg.enabled, "backend": egg.backend,
                                      "compression": egg.compression, "trim": vars(trim)})
        timing_path = build_dir() / "timings" / (target.key + ".json")
        timing_path.parent.mkdir(parents=True, exist_ok=True)
        timing_path.write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
        if action == "release" and target.os != "linux":
            sign_release(target, args.identity, args.notary_profile, output=out)
            run_launcher_smoke(target, out / ("Contents/MacOS/" + app_name() if target.os == "macos" else app_name() + ".exe"))

        companions = []
        if action == "release":
            if target.os == "linux":
                from builder.release import build_linux_installers
                # 独立临时子目录避免与自定义应用名冲突。
                release_dir = Path(tempfile.mkdtemp(dir=out.parent)) / "installers"
                build_linux_installers(target, args.linux_format or ("TGZ", "DEB"),
                                       args.linux_deb_depends, source=out, candidate_dir=release_dir)
                companions.append((release_dir, DIST / "releases" / target.key))
            else:
                manifest = out.parent / (out.name + "-release-manifest.json")
                write_release_manifest(target, out, destination=manifest)
                companions.append((manifest, DIST / manifest.name))
        out = _publish(out.parent, out, DIST / out.name, *companions)
        if action == "run":
            return out
        print("READY:", out)
        for _, delivered in companions:
            print("Release:", delivered)
        return 0
    except subprocess.CalledProcessError as exc:
        print(redact(f"ERROR: command failed with exit code {exc.returncode}: {' '.join(map(str, exc.cmd)) if isinstance(exc.cmd, (list, tuple)) else exc.cmd}"))
        return exc.returncode or 1
    except Exception as exc:
        print(redact(f"ERROR: {type(exc).__name__}: {exc}"))
        if os.environ.get("BUILDER_TRACEBACK") == "1":
            raise
        return 1



if __name__ == "__main__":
    raise SystemExit(main())
