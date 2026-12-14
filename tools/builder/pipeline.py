#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :pipeline.py
@时间    :2026/12/14 16:00:00
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :编排构建和输入锁，协调候选验证、签名与成组发布。
'''

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path

from . import manifest, release
from .application_build import build_python_package
from .config import DIST, Target, current_context, trim_policy, work_dir
from .egg import egg_config
from .input_lock import verify_locked_runtime, write_lock
from .package import _publish, build_launcher, package, write_release_manifest
from .runtime import ensure_runtime, ensure_sdk
from .verify import launcher_path, run_launcher_smoke, run_target_python_smoke, verify
from .wheels import resolve_wheel_records


def _prepare_runtime(target: Target) -> None:
    """先准备完整 SDK，再准备运行时，锁定模式需要核对实际落盘内容。"""
    ensure_sdk(target)
    ensure_runtime(target)
    if current_context().locked:
        verify_locked_runtime(target)


def lock_inputs(target: Target) -> Path:
    """仅解析输入并生成锁，无需编译应用。"""
    _prepare_runtime(target)
    return write_lock(target, resolve_wheel_records(target))


def _validate_candidate(target: Target, out: Path, phase) -> bool:
    """静态验证通过后才运行目标解释器和启动器。"""
    print("[5/6] Static verification")
    if verify(target, out):
        return False
    phase("static-verify")
    print("[6/6] Target runtime smoke")
    run_target_python_smoke(target)
    run_launcher_smoke(target, launcher_path(target, out))
    phase("smoke")
    return True


def _release_companion(target: Target, out: Path, args) -> tuple[Path, Path]:
    """在候选目录中完成发行步骤，签名后的启动器需要再次验证。"""
    if target.os == "linux":
        directory = Path(tempfile.mkdtemp(dir=out.parent)) / "installers"
        release.build_linux_installers(target, args.linux_format or ("TGZ", "DEB"),
                                       args.linux_deb_depends, source=out, candidate_dir=directory)
        return directory, DIST / "releases" / target.key
    release.sign_release(target, args.identity, args.notary_profile, output=out)
    run_launcher_smoke(target, launcher_path(target, out))
    summary = out.parent / (out.name + "-release-manifest.json")
    write_release_manifest(target, out, destination=summary)
    return summary, DIST / summary.name


def build_and_publish(target: Target, args) -> int | Path:
    """普通构建与发行共用候选流水线，交互运行返回已发布路径供解锁后启动。"""
    trim = trim_policy(args.trim_preset).merge(
        site_packages=args.trim_site, site_packages_keep=args.trim_site_keep,
        runtime=args.trim_runtime, runtime_keep=args.trim_runtime_keep,
    )
    egg = egg_config(args.egg, args.egg_key, args.egg_backend, args.egg_compression)
    signing_identity = None
    if args.release and target.os == "macos":
        signing_identity = args.identity or os.environ.get("BUILDER_CODESIGN_IDENTITY")
        if not signing_identity:
            raise RuntimeError("macOS release requires --identity")

    started = time.perf_counter()
    timings = {}

    def phase(name):
        """记录各阶段耗时。"""
        nonlocal started
        now = time.perf_counter()
        timings[name] = round(now - started, 6)
        started = now

    print("[1/6] Runtime + SDK")
    _prepare_runtime(target)
    phase("runtime-sdk")
    print("[2/6] Third-party dependencies")
    records = resolve_wheel_records(target) if current_context().locked else None
    build_python_package(target, trim, egg, signing_identity=signing_identity, records=records)
    phase("dependencies-cython")
    print("[3/6] Target launcher")
    launcher = build_launcher(target, egg)
    phase("launcher-build")
    print("[4/6] Package + native dependency closure")
    out = package(target, launcher, trim, publish=False)
    phase("assembly")
    if not _validate_candidate(target, out, phase):
        return 1
    manifest.write_build_info(out, target, {"egg": egg.enabled, "backend": egg.backend,
                                           "compression": egg.compression, "trim": vars(trim)})
    timing_path = work_dir() / "timings" / (target.key + ".json")
    timing_path.parent.mkdir(parents=True, exist_ok=True)
    timing_path.write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
    companions = [_release_companion(target, out, args)] if args.release else []
    out = _publish(out.parent, out, DIST / out.name, *companions)
    if args.run_app:
        return out
    print("READY:", out)
    for _, delivered in companions:
        print("Release:", delivered)
    return 0
