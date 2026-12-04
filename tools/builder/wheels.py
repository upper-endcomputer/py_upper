#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :wheels.py
@时间    :2026/09/30 22:39:28
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :按目标 ABI 解析和安装 wheel，并记录可供冒烟测试导入的模块。
'''

from __future__ import annotations

from .diagnostics import redact

import csv
import json
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path, PureWindowsPath

from .fs import sha256, EXECUTE_BITS, copy_tree_contents, make_executable
from .input_lock import wheel_records, verify_locked_wheels, _locked_target, locked_wheel_records

from .config import app_dir, wheel_platforms, work_dir, current_context, ROOT, Target, dependency_config, host_target, dependency_specs, optimize_config, pip_cache_dir, pip_transfer_args, python_version, require_local_python, runtime_executable, wheel_dir

WHEEL_MANIFEST = "manifest.json"
MANIFEST_FORMAT = 4


def _find_links() -> list[str]:
    """规范化离线 wheel 来源；相对目录以框架根目录解析。"""
    value = dependency_config().get("find_links", [])
    if value in (None, ""):
        return []
    if not isinstance(value, list):
        raise RuntimeError("[tool.builder.dependencies].find_links must be an array")
    links: list[str] = []
    for item in value:
        value = str(item).strip()
        if not value:
            continue
        if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", value) and not os.path.isabs(value):
            value = str((ROOT / value).resolve())
        links.append(value)
    return links


def _tag_args(target: Target) -> list[str]:
    """为跨解释器下载显式指定目标 Python ABI 及可接受平台标签。

    Wheel compatibility tags, needed only for a foreign interpreter.

    pip already knows the platform and Python version of the interpreter that
    runs it, so these overrides are only meaningful when that interpreter is
    not the target runtime.
    """
    major_minor = ".".join(python_version().split(".")[:2])
    abi = "cp" + major_minor.replace(".", "")
    args = [
        "--implementation", "cp",
        "--python-version", major_minor,
        "--abi", abi,
        "--abi", "abi3",
        "--abi", "none",
    ]
    for platform_tag in wheel_platforms(target):
        args.extend(["--platform", platform_tag])
    return args


def _resolver_args() -> list[str]:
    """生成索引和 find-links 参数；本机及跨目标解析均须遵守相同来源配置。

    Wheel sources from ``[tool.builder.dependencies]``.

    These describe where wheels may come from, not what counts as compatible,
    so they apply to every resolution: an offline wheelhouse has to be honored
    whether pip runs under the target runtime or under the host interpreter.
    """
    args: list[str] = []
    cfg = dependency_config()
    if bool(cfg.get("no_index", False)):
        args.append("--no-index")
    index_url = str(cfg.get("index_url") or "").strip()
    if index_url:
        args.extend(["--index-url", index_url])
    for extra in cfg.get("extra_index_urls", []) if isinstance(cfg.get("extra_index_urls", []), list) else []:
        if str(extra).strip():
            args.extend(["--extra-index-url", str(extra).strip()])
    for link in _find_links():
        args.extend(["--find-links", link])
    return args


def _pip_args(target: Target) -> list[str]:
    """组合目标标签与下载来源参数。"""
    return _tag_args(target) + _resolver_args()


def _has_pip(python: Path) -> bool:
    """运行 pip 版本探针，仅根据退出码判断是否可用。"""
    probe = subprocess.run(
        [str(python), "-m", "pip", "--version"], capture_output=True, text=True, check=False,
    )
    return probe.returncode == 0


def resolution_python(target: Target) -> tuple[Path, list[str]]:
    """仅使用可执行的目标解释器求值 marker；交叉目标必须使用输入锁。"""
    if target != host_target():
        raise RuntimeError("Cross-target dependency resolution requires a target-native input lock; use --locked")
    if target.os == "windows":
        from .runtime import sdk_info
        python = Path(sdk_info(target)["python_executable"])
    else:
        python = runtime_executable(target)
    if not _has_pip(python):
        raise RuntimeError(f"Target Python has no pip: {python}")
    return python, _resolver_args()


def _run(cmd: list[str], cwd: Path | None = None) -> None:
    """输出并执行依赖解析命令；非零退出转换为带命令的 RuntimeError。"""
    print("+", redact(" ".join(map(str, cmd))))
    try:
        subprocess.run(cmd, cwd=cwd, check=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(redact(f"Third-party resolver failed ({exc.returncode}): {' '.join(map(str, cmd))}")) from exc



def _wheel_files(root: Path) -> list[Path]:
    """列出目录直属 wheel 文件并稳定排序。"""
    return sorted(path for path in root.glob("*.whl") if path.is_file())


def _manifest_path(target: Target) -> Path:
    """返回目标 wheel 输入清单路径。"""
    return wheel_dir(target) / WHEEL_MANIFEST


def _requirement_name(spec: str) -> str:
    """提取并规范化 requirement 的发行包名，供直接依赖归属匹配。"""
    match = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)", spec)
    if not match:
        raise RuntimeError(f"Could not parse dependency name: {spec}")
    return re.sub(r"[-_.]+", "-", match.group(1)).lower()


def _dist_name(dist_info: Path) -> str:
    """优先读取 METADATA 中发行名；缺失时从 dist-info 目录名推导。"""
    metadata = dist_info / "METADATA"
    if metadata.exists():
        for line in metadata.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("Name:"):
                return re.sub(r"[-_.]+", "-", line.split(":", 1)[1].strip()).lower()
    stem = dist_info.name[:-len(".dist-info")]
    return re.sub(r"[-_.]+", "-", re.sub(r"-\d.*$", "", stem)).lower()


def _record_import_roots(dist_info: Path) -> set[str]:
    """从该发行包的 RECORD 识别导入根，避免误归属其他包的模块。

    The import roots RECORD says this distribution installed.

    RECORD lists exactly the files the distribution installed. Scanning the
    whole site-packages directory instead would attribute every other
    distribution's modules (and unrelated empty directories) to this one, so a
    smoke test would try to import unrelated test packages.
    """
    names: set[str] = set()
    record = dist_info / "RECORD"
    if not record.exists():
        return names
    with record.open(encoding="utf-8", newline="") as stream:
        for row in csv.reader(stream):
            if not row:
                continue
            entry = row[0]
            head, _, tail = entry.partition("/")
            if head.endswith(".data"):
                bucket, _, content = tail.partition("/")
                if bucket not in {"purelib", "platlib"}:
                    continue
                head, _, tail = content.partition("/")
            if not tail:
                if not head.endswith((".py", ".so", ".pyd")):
                    continue
                head = head.split(".", 1)[0]
            if head.isidentifier():
                names.add(head)
    return names


def _top_level_imports(dist_info: Path) -> list[str]:
    # top_level.txt is optional, and it is a claim about the wheel rather than a
    # record of it. Wheels do get it wrong: PySide2's and shiboken2's both list a
    # bare ``QtCore`` that neither installs, because their modules live under
    # ``PySide2/`` and ``shiboken2/``. Trusting the claim makes the build's own
    # smoke test import a module no distribution provides, so an intact PySide2
    # payload fails [6/6] with "No module named 'QtCore'". Every declared name
    # therefore has to appear in RECORD to count.
    """用安装记录验证声明的顶层模块；没有记录时才采用发行包命名回退。"""
    declared: set[str] = set()
    top = dist_info / "top_level.txt"
    if top.exists():
        for line in top.read_text(encoding="utf-8", errors="replace").splitlines():
            value = line.strip()
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
                declared.add(value)

    installed = _record_import_roots(dist_info)
    if (dist_info / "RECORD").is_file():
        # A metadata-only wheel has an empty set of imports.
        # A name RECORD does not mention is not importable from this
        # distribution. When nothing declared survives, RECORD is the only
        # remaining description of what the distribution installs.
        return sorted(declared & installed) or sorted(installed)
    if declared:
        return sorted(declared)

    fallback = _dist_name(dist_info).replace("-", "_")
    return [fallback] if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", fallback) else []


def _safe_member(name: str) -> Path:
    # Wheel members use POSIX paths regardless of the build host. Reject a
    # Windows path even on Unix, where pathlib would treat its drive as a name.
    """拒绝 wheel 中的绝对路径、盘符、反斜线和父目录段。"""
    parts = name.rstrip("/").split("/")
    if (not name or name.startswith("/") or "\\" in name
            or PureWindowsPath(name).drive or any(part in {"", ".", ".."} for part in parts)):
        raise RuntimeError(f"Unsafe wheel member path: {name}")
    return Path(*parts)


def _wheel_records(path: Path) -> tuple[list[str], Path]:
    """验证 wheel 路径并要求唯一 METADATA，返回成员表与 dist-info 目录。"""
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        dist_infos = [name for name in names if name.endswith(".dist-info/METADATA")]
        if len(dist_infos) != 1:
            raise RuntimeError(f"Wheel must contain exactly one .dist-info/METADATA: {path.name}")
        for name in names:
            _safe_member(name)
        return names, Path(dist_infos[0]).parent


def _destination_for_member(member: Path, site: Path, staging: Path, data_root: str) -> Path | None:
    """把 wheel 各 data bucket 映射到 staging；头文件不进入发布包。"""
    parts = member.parts
    if parts[0] != data_root:
        if parts[0].endswith(".data"):
            raise RuntimeError(f"Invalid wheel .data member: {'/'.join(parts)}")
        return site.joinpath(*parts)
    if len(parts) < 3:
        raise RuntimeError(f"Invalid wheel .data member: {'/'.join(parts)}")
    bucket = parts[1]
    relative = parts[2:]
    if bucket in {"purelib", "platlib"}:
        return site.joinpath(*relative)
    if bucket == "data":
        return staging.joinpath("runtime-data", *relative)
    if bucket == "scripts":
        return staging.joinpath("runtime-data", "bin", *relative)
    if bucket == "headers":
        return None
    raise RuntimeError(f"Unsupported wheel data bucket {bucket!r} in {'/'.join(parts)}")


def _extract_wheel(wheel: Path, site: Path, staging: Path | None = None) -> list[Path]:
    """先验证全部目标路径再写文件；同名相同内容可复用，不同内容报冲突。"""
    staging = staging or site.parent
    _, dist_info = _wheel_records(wheel)
    data_root = dist_info.name[:-len(".dist-info")] + ".data"
    installed: list[Path] = []
    with zipfile.ZipFile(wheel) as archive:
        # Validate every destination before writing any payload, including a
        # malformed .data bucket that appears late in the archive.
        entries = [
            (info, _destination_for_member(_safe_member(info.filename), site, staging, data_root))
            for info in archive.infolist() if not info.is_dir()
        ]
        for info, destination in entries:
            if destination is None:
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            payload = archive.read(info)
            if destination.exists():
                if destination.read_bytes() != payload:
                    raise RuntimeError(f"Wheel file collision with different content: {destination}")
            else:
                destination.write_bytes(payload)
            # Wheel helpers must remain runnable; do not replay restrictive
            # permissions or privileged bits from the archive.
            if info.create_system == 3 and (info.external_attr >> 16) & EXECUTE_BITS:
                make_executable(destination)
            installed.append(destination)
    return installed


def _direct_imports_from_requirements(site: Path) -> list[str]:
    """从已安装元数据提取直接依赖可导入名，供冒烟脚本使用。"""
    wanted = {_requirement_name(spec) for spec in dependency_specs()}
    result: set[str] = set()
    for dist in site.glob("*.dist-info"):
        if dist.is_dir() and _dist_name(dist) in wanted:
            result.update(_top_level_imports(dist))
    return sorted(result)


def _write_manifest(
    target: Target,
    records: list[dict],
    site: Path,
    imports: list[str] | None = None,
) -> Path:
    """记录目标、依赖、wheel 摘要及导入名；可传入裁剪前保留的导入列表。"""
    data = {
        "format": MANIFEST_FORMAT,
        "python": python_version(),
        "target": target.key,
        "target_triple": target.triple,
        "requirements": dependency_specs(),
        "wheels": records,
        "imports": _direct_imports_from_requirements(site) if imports is None else list(imports),
    }
    path = _manifest_path(target)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def acquire_locked_wheels(target: Target) -> list[dict]:
    """按锁中的精确版本和哈希恢复 wheel，不解析传递依赖或宿主 marker。"""
    records = locked_wheel_records(_locked_target(target))
    requirements = []
    names = set()
    for record in records:
        name, digest = record["file"], record["sha256"]
        parts = name.split("-")
        if len(parts) < 5 or not re.fullmatch(r"[A-Za-z0-9_.]+", parts[0]) or not re.fullmatch(r"[A-Za-z0-9_.+!]+", parts[1]):
            raise RuntimeError("Invalid locked wheel name/version")
        names.add(name)
        requirements.append(f"{parts[0]}=={parts[1]} --hash=sha256:{digest}")
    out = wheel_dir(target)
    if out.is_dir() and names == {p.name for p in out.glob("*.whl")}:
        return verify_locked_wheels(target)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, prefix="locked-") as temporary:
        candidate = Path(temporary) / "wheels"
        candidate.mkdir()
        requirements_path = Path(temporary) / "requirements.txt"
        requirements_path.write_text("\n".join(requirements), encoding="utf-8")
        if records:
            _run([str(require_local_python()), "-m", "pip", "download", "--no-deps", "--require-hashes",
                  "--only-binary=:all:", "--dest", str(candidate), "-r", str(requirements_path)]
                 + pip_transfer_args() + _pip_args(target), cwd=app_dir())
        if {p.name for p in candidate.glob("*.whl")} != names:
            raise RuntimeError("Downloaded wheel set differs from input lock")
        for record in records:
            if sha256(candidate / record["file"]) != record["sha256"].lower():
                raise RuntimeError("Downloaded wheel checksum differs from input lock")
        if out.exists():
            shutil.rmtree(out)
        candidate.rename(out)
    return verify_locked_wheels(target)


def resolve_wheels(target: Target) -> Path:
    """锁定模式核验现有 wheel 集合与摘要；非锁定模式重新解析目标二进制依赖。"""
    resolve_wheel_records(target)
    return wheel_dir(target)


def resolve_wheel_records(target: Target) -> list[dict]:
    """返回本次解析或验锁得到的 wheel 摘要，供安装和清单共用。"""
    out = wheel_dir(target)
    if current_context().locked:
        return acquire_locked_wheels(target)

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    specs = dependency_specs()
    if not specs:
        _write_manifest(target, [], work_dir() / "staging" / target.key / "site-packages")
        return []

    python, tag_args = resolution_python(target)
    # Downloads go through a builder-owned cache so repeated builds and CI runs
    # do not refetch multi-hundred-megabyte wheels such as PySide6 Addons.
    cmd = [
        str(python), "-m", "pip", "download",
        "--disable-pip-version-check", "--only-binary=:all:", "--prefer-binary",
        "--cache-dir", str(pip_cache_dir()),
        "--dest", str(out),
    ] + pip_transfer_args() + tag_args + specs
    _run(cmd, cwd=app_dir())
    wheels = _wheel_files(out)
    if not wheels:
        raise RuntimeError(f"No compatible binary wheel resolved for {target.key} / Python {python_version()}")
    for wheel in wheels:
        _wheel_records(wheel)
    stage_site = work_dir() / "staging" / target.key / "site-packages"
    records = wheel_records(target)
    _write_manifest(target, records, stage_site)
    return records


def optimize_site(site: Path, target: Target | None = None, trim=None) -> dict[str, int]:
    """按显式策略移除缓存、开发负载及 Qt 冗余，再应用声明式裁剪规则。"""
    cfg = optimize_config()
    profile = str(cfg.get("profile") or "safe").lower()
    if profile not in {"safe", "aggressive"}:
        raise RuntimeError("[tool.builder.optimize].profile must be 'safe' or 'aggressive'")
    removed_files = removed_dirs = 0
    remove_caches = bool(cfg.get("remove_python_caches", True))
    for path in sorted(site.rglob("*"), key=lambda value: len(value.parts), reverse=True):
        if remove_caches and path.is_dir() and path.name == "__pycache__":
            shutil.rmtree(path)
            removed_dirs += 1
        elif remove_caches and path.is_file() and path.suffix.lower() in {".pyc", ".pyo"}:
            path.unlink()
            removed_files += 1
    # Debug symbol bundles are not runtime payload: they bloat the app and are
    # not loadable, so they are always dropped regardless of the profile.
    for path in sorted(site.rglob("*.dSYM"), key=lambda value: len(value.parts), reverse=True):
        if path.is_dir():
            shutil.rmtree(path)
            removed_dirs += 1

    remove_tests = bool(cfg.get("remove_tests", False)) or profile == "aggressive"
    remove_docs = bool(cfg.get("remove_docs", False)) or profile == "aggressive"
    removable_dirs: set[str] = set()
    if remove_tests:
        removable_dirs.update({"tests", "test"})
    if remove_docs:
        removable_dirs.update({"docs", "examples", "benchmarks"})
    for path in sorted(site.rglob("*"), key=lambda value: len(value.parts), reverse=True):
        if path.is_dir() and path.name.lower() in removable_dirs:
            shutil.rmtree(path)
            removed_dirs += 1

    if target is not None:
        from .qt_prune import prune as prune_qt

        qt = prune_qt(site, target)
        if qt:
            print(
                f"Qt pruning: removed {qt['files']} file(s) and {qt['dirs']} director(ies), "
                f"freed {qt['bytes'] / 1_000_000:.0f} MB"
            )
            removed_files += qt["files"]
            removed_dirs += qt["dirs"]

    if trim is not None and trim.has_site_rules:
        from .trim import trim_tree

        report = trim_tree(site, trim.site_packages, trim.site_packages_keep)
        if report:
            print(report.describe("site-packages"))
            removed_files += report.removed_files
            removed_dirs += report.removed_dirs
    return {"removed_files": removed_files, "removed_dirs": removed_dirs}


def _installed_wheels(target: Target, records: list[dict]) -> Path:
    """按 wheel 内容复用未裁剪安装树；完整解包后发布，应用源码和裁剪不进入缓存。"""
    digest = hashlib.sha256(Path(__file__).read_bytes())
    for record in records:
        digest.update(record["file"].encode())
        digest.update(record["sha256"].encode())
    key = digest.hexdigest()
    parent = work_dir() / "cache" / "wheel-install" / target.key
    parent.mkdir(parents=True, exist_ok=True)
    cached = parent / "current"
    marker = cached / "input.sha256"
    if marker.is_file() and marker.read_text(encoding="utf-8") == key:
        print("Wheel installation: reusing untrimmed cache")
        return cached / "payload"
    with tempfile.TemporaryDirectory(prefix="install-", dir=parent) as temporary:
        candidate = Path(temporary) / "candidate"
        payload = candidate / "payload"
        site = payload / "site-packages"
        site.mkdir(parents=True)
        for record in records:
            _extract_wheel(wheel_dir(target) / record["file"], site, payload)
        (candidate / "input.sha256").write_text(key, encoding="utf-8")
        if cached.exists():
            shutil.rmtree(cached)
        candidate.replace(cached)
    return cached / "payload"


def install_wheels(target: Target, staging: Path, trim=None, *, records=None) -> Path:
    """安装目标 wheel 并在裁剪前记录导入名，最后写入完整输入清单。"""
    if records is None:
        records = resolve_wheel_records(target)
    out = wheel_dir(target)
    site = staging / "site-packages"
    site.mkdir(parents=True, exist_ok=True)
    copy_tree_contents(_installed_wheels(target, records), staging, replace=False)
    # Record the distributions' import names before any trim runs: the release
    # preset removes ``*.dist-info``/``*.egg-info``, and once the metadata is
    # gone the manifest has nothing left to derive the smoke-test imports from.
    imports = _direct_imports_from_requirements(site)
    optimize = optimize_site(site, target, trim)
    _write_manifest(target, records, site, imports)
    if optimize["removed_files"] or optimize["removed_dirs"]:
        print(f"Third-party optimization: removed {optimize['removed_files']} files and {optimize['removed_dirs']} directories")
    return out
