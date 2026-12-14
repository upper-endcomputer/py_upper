#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :input_lock.py
@时间    :2026/09/30 14:12:55
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :记录和检查 runtime、SDK 与 wheel 输入。依赖可重放不等于产物字节级可复现。
'''

from __future__ import annotations

import json
import re
import tempfile
from urllib.parse import urlsplit
from pathlib import Path

from .fs import sha256

from .config import pbs_release, current_context, lock_path, dependency_specs, Target, app_config_label, load_app_config, python_version, runtime_provider, runtime_spec, wheel_dir
from .manifest import manifest_hash, read_manifest

FORMAT = 5



def wheel_records(directory: Path) -> list[dict]:
    """按文件名稳定排序记录 wheel 的名称、内容摘要和大小。"""
    return [
        {"file": path.name, "sha256": sha256(path), "size": path.stat().st_size}
        for path in sorted(directory.glob("*.whl"))
    ]


def _marker(root: Path, name: str) -> dict:
    """读取输入目录中的 JSON 标记；不存在或顶层不是对象时返回空字典。"""
    path = root / name
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def _pbs_record(target: Target, label: str, marker: dict) -> dict:
    """写锁和验锁共用各类 PBS 归档的身份字段。"""
    windows_embed = label == "runtime" and target.os == "windows"
    fields = ("asset", "url", "sha256", "python", "target", "source" if windows_embed else "tag")
    if not isinstance(marker, dict) or any(
        not isinstance(marker.get(key), str) or not marker[key].strip() for key in fields
    ):
        raise RuntimeError(f"Incomplete PBS {label} record for {target.key}")
    if (not re.fullmatch(r"[0-9a-fA-F]{64}", marker["sha256"])
            or marker["target"] != target.key or marker["python"] != python_version()
            or (windows_embed and marker["source"] != "python.org")):
        raise RuntimeError(f"Invalid PBS {label} record for {target.key}")
    if (Path(marker["asset"]).name != marker["asset"] or "\\" in marker["asset"]
            or marker["asset"] in {".", ".."} or urlsplit(marker["url"]).scheme not in {"https", "http"}
            or (not windows_embed and not re.fullmatch(r"[A-Za-z0-9_.-]+", marker["tag"]))):
        raise RuntimeError(f"Invalid PBS {label} archive location")
    return {key: marker[key] for key in fields}


def _read_lock(*, create: bool = False) -> dict:
    """只有首次写入允许缺少锁。任何现存锁必须可读且与当前项目契约匹配。"""
    path = lock_path()
    project = str(load_app_config().get("project", {}).get("name") or "builder")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        if create and not path.is_symlink():
            return {"format": FORMAT, "project": project, "python": python_version(),
                    "runtime_provider": runtime_provider(), "targets": {}}
        raise RuntimeError(f"Lock file not found: {path}; run python tools/build.py --lock") from exc
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Cannot read lock file {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Invalid lock root: expected object")
    if data.get("format") != FORMAT:
        raise RuntimeError(f"Unsupported lock format: {data.get('format')!r}")
    if data.get("python") != python_version() or data.get("runtime_provider") != runtime_provider():
        raise RuntimeError("Lock Python/runtime provider does not match app configuration")
    if data.get("project") != project:
        raise RuntimeError(f"Lock project does not match app configuration: {path}")
    targets = data.get("targets")
    if not isinstance(targets, dict) or not all(isinstance(item, dict) for item in targets.values()):
        raise RuntimeError("Invalid lock targets: expected object")
    return data


def write_lock(target: Target, records=None) -> Path:
    """仅更新当前目标，同目录替换成功前保留原锁。"""
    data = _read_lock(create=True)
    spec = runtime_spec(target)
    manifest = read_manifest(spec.root)
    target_data: dict = {
        "runtime_manifest_sha256": manifest_hash(manifest),
        "requirements": dependency_specs(),
        "wheels": wheel_records(wheel_dir(target)) if records is None else records,
    }
    if runtime_provider() == "pbs":
        for label, root in (("runtime", spec.root), ("sdk", spec.sdk_root)):
            marker = _marker(root, f".builder-{label}.json")
            target_data[label] = _pbs_record(target, label, marker)
    data["targets"][target.key] = target_data
    path = lock_path()
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".builder-lock-") as directory:
        temporary = Path(directory) / path.name
        temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        temporary.replace(path)
    return path


def _locked_target(target: Target) -> dict:
    """对照锁文件检查目标 runtime、SDK 与 wheel；输入不一致时阻止继续构建。"""
    targets = _read_lock()["targets"]
    target_data = targets.get(target.key)
    if not isinstance(target_data, dict):
        raise RuntimeError(f"Target {target.key} is not present in {lock_path()}")
    if target_data.get("requirements") != dependency_specs():
        raise RuntimeError(
            f"Lock dependency requirements do not match {app_config_label()}"
        )

    _validate_locked_wheels(target_data.get("wheels"))
    if runtime_provider() == "pbs":
        for label in ("sdk", "runtime"):
            record = _pbs_record(target, label, target_data.get(label))
            if "tag" in record and pbs_release() and record["tag"] != pbs_release():
                raise RuntimeError("Lock PBS release does not match app configuration")
    return target_data


def locked_input(target: Target, label: str) -> dict | None:
    """锁定模式直接提供已验证归档身份，供现有下载流程消费。"""
    if not current_context().locked:
        return None
    return _pbs_record(target, label, _locked_target(target).get(label))


def verify_locked_runtime(target: Target) -> None:
    """在构建前核验 runtime 清单和 runtime/SDK 归档记录。"""
    target_data = _locked_target(target)
    spec = runtime_spec(target)
    manifest = read_manifest(spec.root)
    expected_manifest = target_data.get("runtime_manifest_sha256")
    if manifest_hash(manifest) != expected_manifest:
        raise RuntimeError(f"Runtime manifest checksum mismatch for {target.key}")

    if runtime_provider() == "pbs":
        for label, root, marker_name in (
            ("runtime", spec.root, ".builder-runtime.json"),
            ("sdk", spec.sdk_root, ".builder-sdk.json"),
        ):
            current = _marker(root, marker_name)
            if not current:
                raise RuntimeError(f"Locked build requires cached PBS {label}: {root}")
            expected = _pbs_record(target, label, target_data.get(label))
            if any(current.get(key) != value for key, value in expected.items()):
                raise RuntimeError(f"Locked PBS {label} mismatch for {target.key}")


def locked_wheel_records(target: Target) -> list[dict]:
    """从应用输入锁读取目标 wheel 记录，供下载和文件校验共用。"""
    return _locked_target(target)["wheels"]


def _validate_locked_wheels(records: object) -> None:
    """拒绝不含唯一文件名和完整 SHA256 的 wheel 记录。"""
    if not isinstance(records, list):
        raise RuntimeError("Locked wheels must be an array")
    names = set()
    for record in records:
        if not isinstance(record, dict):
            raise RuntimeError("Invalid locked wheel record")
        name, digest = record.get("file"), record.get("sha256")
        if (not isinstance(name, str) or not name.endswith(".whl")
                or "/" in name or "\\" in name or name in names
                or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest)):
            raise RuntimeError("Invalid locked wheel filename or checksum")
        names.add(name)


def verify_locked_wheels(directory: Path, locked_records: list[dict]) -> list[dict]:
    """用已读取的锁记录校验缓存或下载候选，返回实际文件摘要。"""
    expected = {record["file"]: record["sha256"].lower() for record in locked_records}
    verified = wheel_records(directory)
    actual = {record["file"] for record in verified}
    if actual != expected.keys():
        raise RuntimeError(f"Locked wheel set mismatch: expected {sorted(expected)}, found {sorted(actual)}")
    for record in verified:
        name = record["file"]
        if record["sha256"] != expected[name]:
            raise RuntimeError(f"Locked wheel checksum mismatch: {name}")
    return verified
