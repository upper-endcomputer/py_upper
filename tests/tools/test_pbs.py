#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_pbs.py
@时间    :2026/09/30 22:39:28
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证 PBS 资产选择及 SDK 布局。
'''

from __future__ import annotations

import io
import json
import urllib.error
import zipfile

import pytest


DIGEST = "a" * 64


def _checksums(*names):
    """为指定资产名生成固定 SHA-256 的测试清单。"""
    return "".join(f"{DIGEST}  {name}\n" for name in names)


def _target():
    """固定测试的 macOS ARM64 目标及其运行时配置。"""
    from builder.config import TARGETS
    return TARGETS["macos-arm64"]


@pytest.mark.parametrize("release", ["", "20250723", "20250801"])
def test_sdk_cache_honors_explicit_release(tmp_path, monkeypatch, release):
    """自动或匹配 release 复用 SDK，固定 release 改变时必须重新解析。"""
    from builder import pbs

    target = _target()
    (tmp_path / pbs.SDK_MARKER).write_text(json.dumps({
        "format": 2, "target": target.key, "python": "3.13.5", "tag": "20250723",
    }), encoding="utf-8")
    monkeypatch.setattr(pbs, "pbs_sdk_dir", lambda _: tmp_path)
    monkeypatch.setattr(pbs, "python_version", lambda: "3.13.5")
    monkeypatch.setattr(pbs, "pbs_release", lambda: release)

    def resolve_again(_):
        """停止于缓存失效后的解析边界，避免测试发起下载。"""
        raise RuntimeError("SDK inputs re-resolved")

    monkeypatch.setattr(pbs, "resolve_inputs", resolve_again)
    if release == "20250801":
        with pytest.raises(RuntimeError, match="SDK inputs re-resolved"):
            pbs.ensure_pbs_sdk(target)
    else:
        assert pbs.ensure_pbs_sdk(target) == tmp_path


@pytest.mark.parametrize("token", [None, "unused-stale-token"])
@pytest.mark.parametrize("target_name", [
    "windows-x86", "windows-x86_64", "windows-arm64", "linux-x86_64", "linux-arm64",
    "macos-x86_64", "macos-arm64",
])
def test_cold_resolution_does_not_need_github_api_or_login(tmp_path, monkeypatch, token, target_name):
    """验证冷启动仅依赖公开元数据和校验清单，不需要 GitHub 登录。"""
    from builder import net, pbs
    from builder.config import TARGETS

    target = TARGETS[target_name]
    tag = "20250723"
    prefix = f"https://github.com/astral-sh/python-build-standalone/releases/download/{tag}/"
    runtime = f"cpython-3.13.5+{tag}-{target.triple}-install_only_stripped.tar.gz"
    sdk = f"cpython-3.13.5+{tag}-{target.triple}-pgo-full.tar.zst"
    digest = "a" * 64
    metadata = {pbs.metadata_key(target, "3.13.5"): {"url": prefix + runtime, "sha256": "b" * 64}}
    monkeypatch.setattr(pbs, "_METADATA_CACHE", tmp_path / "metadata.json")
    monkeypatch.setattr(pbs, "python_version", lambda: "3.13.5")
    monkeypatch.setattr(pbs, "pbs_release", lambda: "")
    for key in ("GH_TOKEN", "GITHUB_TOKEN"):
        if token is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, token)
    requests = []

    def public_downloads_only(request, timeout):
        """断言公开资产请求未携带 Authorization。"""
        url = request.full_url
        requests.append(url)
        if url.startswith("https://api.github.com/"):
            raise urllib.error.HTTPError(url, 403, "API rate limit exceeded", {}, None)
        assert "Authorization" not in request.headers
        if url == pbs.PBS_RUNTIME_METADATA_URLS[0]:
            return io.BytesIO(json.dumps(metadata).encode())
        if url == prefix + "SHA256SUMS":
            return io.BytesIO(f"{digest}  {sdk}\n".encode())
        raise AssertionError(url)

    monkeypatch.setattr(net.urllib.request, "urlopen", public_downloads_only)
    result = pbs.resolve_inputs(target)

    assert result.sdk.name == sdk
    assert result.sdk.sha256 == digest
    assert requests == [pbs.PBS_RUNTIME_METADATA_URLS[0], prefix + "SHA256SUMS"]


def test_release_checksums_preserve_hashes_and_encode_download_names():
    """验证清单摘要保持不变且下载名进行正确 URL 编码。"""
    from builder.pbs import release_assets

    name = "cpython-3.13.5+20250723-aarch64-apple-darwin-pgo+lto-full.tar.zst"
    # Both text and binary sha256sum markers, CRLF, and uppercase hex are valid.
    assets = release_assets(f"{DIGEST.upper()} *{name}\r\n{DIGEST}  extra.txt\r\n", "20250723")

    assert assets[0].name == name
    assert assets[0].sha256 == DIGEST
    assert assets[0].url.endswith("cpython-3.13.5%2B20250723-aarch64-apple-darwin-pgo%2Blto-full.tar.zst")
    assert assets[1].name == "extra.txt"


@pytest.mark.parametrize("checksums", [
    "", "\n", "<html>login required</html>", "a" * 63 + "  asset.tar.zst",
    f"{DIGEST}  ../escape", f"{DIGEST}  C:\\escape", _checksums("duplicate", "duplicate"),
])
def test_release_checksums_reject_corruption(checksums):
    """验证损坏或不合法的校验清单会被拒绝。"""
    from builder.pbs import release_assets

    with pytest.raises(RuntimeError, match="PBS SHA256SUMS.*20250723"):
        release_assets(checksums, "20250723")


def test_release_download_failure_is_visible_without_api_fallback():
    """验证公开清单下载失败保留原 HTTP 错误，不偷偷切换 API。"""
    from builder.pbs import resolve_pbs_inputs
    from io import BytesIO

    def fail_download(url):
        """模拟公开下载地址返回禁止访问错误。"""
        raise urllib.error.HTTPError(url, 403, "Forbidden", {}, BytesIO(b"Forbidden"))

    with pytest.raises(urllib.error.HTTPError) as error:
        resolve_pbs_inputs(
            lambda _: pytest.fail("must not fall back to GitHub API"),
            "20250723", _target(), "3.13.5", fetch_text=fail_download,
        )
    assert error.value.code == 403
    # 使用真实 HTTP 响应形态的流，让全部支持版本初始化 addinfourl；
    # Python 3.8/3.9 在 fp=None 时不会生成 .url，不能用该假对象断言响应 URL。
    assert error.value.filename.endswith("/20250723/SHA256SUMS")
    assert error.value.url.endswith("/20250723/SHA256SUMS")
    assert error.value.read() == b"Forbidden"


def test_explicit_release_never_substitutes_a_different_version():
    """验证指定发行版找不到目标 Python 时不替换成其他版本。"""
    from builder.pbs import resolve_pbs_inputs

    with pytest.raises(RuntimeError, match="Requested Python: 3.13.5") as error:
        resolve_pbs_inputs(
            lambda _: pytest.fail("explicit releases must not use metadata"),
            "20241016", _target(), "3.13.5",
            fetch_text=lambda _: _checksums(
                "cpython-3.11.10+20241016-aarch64-apple-darwin-install_only_stripped.tar.gz",
                "cpython-3.11.10+20241016-aarch64-apple-darwin-pgo+lto-full.tar.zst",
            ),
        )
    assert "Available SDK Python versions: 3.11.10" in str(error.value)


def test_sdk_download_verifies_release_checksum_before_extraction(tmp_path, monkeypatch):
    """验证 SDK 下载摘要不匹配时不会创建解压产物。"""
    from builder import pbs

    sdk_name = "cpython-3.13.5+20250723-x86_64-pc-windows-msvc-pgo-full.tar.zst"
    sdk = pbs.release_assets(_checksums(sdk_name), "20250723")[0]
    monkeypatch.setattr(pbs, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(pbs, "pbs_sdk_dir", lambda _: tmp_path / "sdk")
    monkeypatch.setattr(pbs, "resolve_inputs", lambda _: pbs.PBSInputs("20250723", sdk, sdk, "release"))

    def corrupted_download(url, destination):
        """写入故意不匹配发行摘要的 SDK 下载内容。"""
        destination.parent.mkdir(parents=True)
        destination.write_bytes(b"corrupted archive")

    monkeypatch.setattr(pbs, "download", corrupted_download)
    monkeypatch.setattr(pbs, "_safe_extract_zst", lambda *_: pytest.fail("must validate before extraction"))
    with pytest.raises(RuntimeError, match="PBS SDK SHA256 mismatch"):
        pbs.ensure_pbs_sdk(_windows_target())
    assert not (tmp_path / "sdk").exists()


def test_exact_pbs_metadata_entry_maps_31110_to_20241016():
    """验证精确元数据条目映射到对应 Python 版本的已知发行资产。"""
    from builder.pbs import metadata_asset, metadata_key

    target = _target()
    data = {
        metadata_key(target, "3.11.10"): {
            "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20241016/cpython-3.11.10%2B20241016-aarch64-apple-darwin-install_only_stripped.tar.gz",
            "sha256": "a5a224138a526acecfd17210953d76a28487968a767204902e2bde809bb0e759",
        }
    }
    asset = metadata_asset(data, target, "3.11.10")
    assert asset is not None
    assert asset.name == "cpython-3.11.10+20241016-aarch64-apple-darwin-install_only_stripped.tar.gz"
    assert asset.sha256.startswith("a5a224")


def test_pbs_auto_resolves_one_release_and_requires_sdk(tmp_path, monkeypatch):
    """验证自动解析在同一发行版本内选择运行时和完整 SDK。"""
    from builder.pbs import PBS_RELEASE_URL, PBS_RUNTIME_METADATA_URLS, metadata_key, resolve_pbs_inputs

    target = _target()
    runtime_url = "https://github.com/astral-sh/python-build-standalone/releases/download/20241016/cpython-3.11.10%2B20241016-aarch64-apple-darwin-install_only_stripped.tar.gz"
    sdk_name = "cpython-3.11.10+20241016-aarch64-apple-darwin-pgo+lto-full.tar.zst"
    metadata = {metadata_key(target, "3.11.10"): {"url": runtime_url, "sha256": "runtime"}}
    checksums_url = PBS_RELEASE_URL.format(tag="20241016") + "/SHA256SUMS"
    calls=[]
    from builder import pbs
    # The metadata index is cached on disk. A test must never write its fixture
    # into the project's real cache: a leftover fake index then makes every
    # later build fail with a misleading "No PBS runtime metadata" error.
    monkeypatch.setattr(pbs, "_METADATA_CACHE", tmp_path / "uv-download-metadata.json")
    def fetch(url):
        """按 URL 提供固定元数据与校验清单并记录请求。"""
        calls.append(url)
        if url in PBS_RUNTIME_METADATA_URLS:
            return metadata
        if url == checksums_url:
            return _checksums(sdk_name)
        raise AssertionError(url)
    result = resolve_pbs_inputs(fetch, "", target, "3.11.10", fetch_text=fetch)
    assert result.tag == "20241016"
    assert result.sdk.name == sdk_name
    assert result.sdk.sha256 == DIGEST
    assert calls == [PBS_RUNTIME_METADATA_URLS[0], checksums_url]


def test_pbs_release_without_sha256sums_uses_the_full_build_metadata_asset(tmp_path, monkeypatch):
    """验证无校验清单时仅采用带摘要的完整构建元数据资产。

    PBS releases before 20210724 publish no SHA256SUMS and no install-only
    runtime, so uv's metadata points at the full build, which is also the SDK.

    Python 3.8.10 — the newest Windows version CPython publishes an embeddable
    ZIP for — only exists in such a release, so the 3.8 compatibility build
    resolved every asset through this path.
    """
    from builder import pbs
    from builder.pbs import PBS_RELEASE_URL, metadata_key, resolve_pbs_inputs

    target = _windows_target()
    tag = "20210506"
    sdk_name = "cpython-3.8.10-x86_64-pc-windows-msvc-shared-pgo-20210506T0943.tar.zst"
    metadata = {
        metadata_key(target, "3.8.10"): {
            "url": PBS_RELEASE_URL.format(tag=tag) + "/" + sdk_name,
            "sha256": DIGEST,
        }
    }
    monkeypatch.setattr(pbs, "_METADATA_CACHE", tmp_path / "uv-download-metadata.json")

    def fetch_json(candidate):
        """返回候选索引中的完整构建元数据。"""
        assert candidate in pbs.PBS_RUNTIME_METADATA_URLS
        return metadata

    def fetch_text(candidate):
        """模拟指定发行版不存在 SHA256SUMS。"""
        assert candidate == PBS_RELEASE_URL.format(tag=tag) + "/SHA256SUMS"
        raise urllib.error.HTTPError(candidate, 404, "Not Found", {}, None)

    result = resolve_pbs_inputs(fetch_json, "", target, "3.8.10", fetch_text=fetch_text)

    assert result.tag == tag
    assert result.source == "metadata-full"
    assert result.runtime.name == sdk_name
    assert result.sdk == result.runtime
    assert result.sdk.sha256 == DIGEST


def test_pbs_missing_checksums_rejects_an_install_only_metadata_asset(tmp_path, monkeypatch):
    """验证缺少校验清单时不能用无 SDK 的仅安装资产代替完整构建。

    An install-only archive cannot stand in for the SDK, so a release that
    has neither SHA256SUMS nor a full-build metadata entry must fail loudly."""
    from builder import pbs
    from builder.pbs import PBS_RELEASE_URL, metadata_key, resolve_pbs_inputs

    target = _target()
    tag = "20241016"
    runtime_name = "cpython-3.11.10+20241016-aarch64-apple-darwin-install_only_stripped.tar.gz"
    metadata = {
        metadata_key(target, "3.11.10"): {
            "url": PBS_RELEASE_URL.format(tag=tag) + "/" + runtime_name,
            "sha256": DIGEST,
        }
    }
    monkeypatch.setattr(pbs, "_METADATA_CACHE", tmp_path / "uv-download-metadata.json")

    def fetch_text(candidate):
        """模拟校验清单缺失以覆盖元数据回退约束。"""
        raise urllib.error.HTTPError(candidate, 404, "Not Found", {}, None)

    with pytest.raises(RuntimeError, match="not a full build"):
        resolve_pbs_inputs(lambda _: metadata, "", target, "3.11.10", fetch_text=fetch_text)


def test_pbs_explicit_old_release_without_checksums_is_actionable():
    """验证指定旧发行版无清单时提供可操作的错误信息。"""
    from builder.pbs import PBS_RELEASE_URL, resolve_pbs_inputs

    def fetch_text(candidate):
        """确认请求指定旧发行版并模拟清单缺失。"""
        assert candidate == PBS_RELEASE_URL.format(tag="20210506") + "/SHA256SUMS"
        raise urllib.error.HTTPError(candidate, 404, "Not Found", {}, None)

    with pytest.raises(RuntimeError, match="predate that inventory"):
        resolve_pbs_inputs(
            lambda _: pytest.fail("explicit releases must not fetch metadata"),
            "20210506", _target(), "3.8.10", fetch_text=fetch_text,
        )


def test_pbs_metadata_index_falls_back_when_uv_moves_the_file(tmp_path, monkeypatch):
    """验证索引地址迁移时尝试下一候选地址。

    uv reorganised its tree once (crates/uv-python -> crates/uv-python-managed)
    and the old raw URL started returning 404, which took down every build with a
    cold cache. The next candidate must be used instead of failing the build."""
    from builder import pbs
    from builder.pbs import PBS_RELEASE_URL, PBS_RUNTIME_METADATA_URLS, metadata_key, resolve_pbs_inputs

    target = _target()
    runtime_url = "https://github.com/astral-sh/python-build-standalone/releases/download/20241016/cpython-3.11.10%2B20241016-aarch64-apple-darwin-install_only_stripped.tar.gz"
    sdk_name = "cpython-3.11.10+20241016-aarch64-apple-darwin-pgo+lto-full.tar.zst"
    metadata = {metadata_key(target, "3.11.10"): {"url": runtime_url, "sha256": "runtime"}}
    checksums_url = PBS_RELEASE_URL.format(tag="20241016") + "/SHA256SUMS"

    monkeypatch.setattr(pbs, "_METADATA_CACHE", tmp_path / "uv-download-metadata.json")
    moved, calls = PBS_RUNTIME_METADATA_URLS[0], []

    def fetch(url):
        """模拟首个索引失效和后续地址成功。"""
        calls.append(url)
        if url == moved:
            raise OSError("HTTP Error 404: Not Found")
        if url in PBS_RUNTIME_METADATA_URLS:
            return metadata
        if url == checksums_url:
            return _checksums(sdk_name)
        raise AssertionError(url)

    result = resolve_pbs_inputs(fetch, "", target, "3.11.10", fetch_text=fetch)
    assert result.tag == "20241016"
    assert result.sdk.name == sdk_name
    assert calls == [moved, PBS_RUNTIME_METADATA_URLS[1], checksums_url]


def test_pbs_metadata_index_error_names_every_candidate(tmp_path, monkeypatch):
    """验证全部索引不可用时错误列出所有尝试地址。"""
    from builder import pbs
    from builder.pbs import PBS_RUNTIME_METADATA_URLS, resolve_pbs_inputs

    monkeypatch.setattr(pbs, "_METADATA_CACHE", tmp_path / "uv-download-metadata.json")

    def fetch(url):
        """对每个候选地址注入下载失败。"""
        raise OSError("HTTP Error 404: Not Found")

    try:
        resolve_pbs_inputs(fetch, "", _target(), "3.11.10", fetch_text=fetch)
    except RuntimeError as exc:
        message = str(exc)
    else:
        raise AssertionError("resolve_pbs_inputs should fail when no index is reachable")
    for url in PBS_RUNTIME_METADATA_URLS:
        assert url in message


def test_pbs_explicit_release_uses_only_public_checksums():
    """验证显式发行版通过公开校验清单解析资产。"""
    from builder.pbs import resolve_pbs_inputs, PBS_RELEASE_URL

    def fetch(url):
        """返回目标发行版的运行时及 SDK 校验记录。"""
        assert url == PBS_RELEASE_URL.format(tag="20241016") + "/SHA256SUMS"
        return _checksums(
            "cpython-3.11.10+20241016-aarch64-apple-darwin-install_only_stripped.tar.gz",
            "cpython-3.11.10+20241016-aarch64-apple-darwin-pgo+lto-full.tar.zst",
        )
    result = resolve_pbs_inputs(
        lambda _: pytest.fail("explicit release must not fetch metadata/API"),
        "20241016", _target(), "3.11.10", fetch_text=fetch,
    )
    assert result.runtime.name.endswith("install_only_stripped.tar.gz")
    assert result.runtime.sha256 == DIGEST
    assert result.sdk.sha256 == DIGEST


def test_no_runtime_asset_error_is_actionable():
    """验证无匹配运行时的错误报告请求版本和可用版本。"""
    from builder.pbs import no_asset_error, release_assets

    release = release_assets(_checksums(
        "cpython-3.10.15+20241016-aarch64-apple-darwin-install_only_stripped.tar.gz",
        "cpython-3.10.15+20241016-aarch64-apple-darwin-pgo+lto-full.tar.zst",
    ), "20241016")
    error = no_asset_error("20241016", _target(), "3.11.10", release, missing_runtime=True, missing_sdk=True)
    text = str(error)
    assert "Requested Python: 3.11.10" in text
    assert "Available runtime Python versions: 3.10.15" in text


def _windows_target():
    """配置 Windows x64 目标供 SDK 布局测试。"""
    from builder.config import TARGETS
    return TARGETS["windows-x86_64"]


def _fake_sdk(root, python_exe: str, include: str) -> None:
    """创建带 Python 元数据和头文件的最小 SDK 布局。

    A PBS SDK tree reduced to the two things the layout helpers resolve."""
    import json

    (root / "install").mkdir(parents=True, exist_ok=True)
    executable = root / python_exe
    executable.parent.mkdir(parents=True, exist_ok=True)
    executable.write_bytes(b"")
    include_dir = root / include
    include_dir.mkdir(parents=True, exist_ok=True)
    (include_dir / "Python.h").write_text("", encoding="utf-8")
    (root / "PYTHON.json").write_text(
        json.dumps({"python_exe": python_exe, "python_paths": {"include": include}}), encoding="utf-8"
    )


def test_sdk_info_finds_the_windows_interpreter_that_python_json_records(tmp_path, monkeypatch):
    """验证 Windows SDK 优先采用元数据记录的解释器和头文件路径。

    A Windows PBS tree has no install/bin: python.exe sits next to python3XX.dll.
    Searching for POSIX names reported a complete SDK as missing an interpreter."""
    import json
    from builder import pbs

    root = tmp_path / "sdk"
    _fake_sdk(root, "install/python.exe", "install/include")
    (root / pbs.SDK_MARKER).write_text(json.dumps({"format": 2, "python": "3.11.13"}), encoding="utf-8")
    monkeypatch.setattr(pbs, "ensure_pbs_sdk", lambda target: root)
    monkeypatch.setattr(pbs, "python_version", lambda: "3.11.13")

    info = pbs.sdk_info(_windows_target())

    assert info["python_executable"] == str(root / "install" / "python.exe")
    assert info["include_dir"] == str(root / "install" / "include")
    assert info["python_tag"] == "cp311"


def test_sdk_info_still_reads_the_posix_layout(tmp_path, monkeypatch):
    """验证 SDK 探测也支持 POSIX 的 bin 与版本化 include 目录。"""
    import json
    from builder import pbs

    root = tmp_path / "sdk"
    _fake_sdk(root, "install/bin/python3.11", "install/include/python3.11")
    (root / pbs.SDK_MARKER).write_text(json.dumps({"format": 2, "python": "3.11.13"}), encoding="utf-8")
    monkeypatch.setattr(pbs, "ensure_pbs_sdk", lambda target: root)
    monkeypatch.setattr(pbs, "python_version", lambda: "3.11.13")

    info = pbs.sdk_info(_target())

    assert info["python_executable"] == str(root / "install" / "bin" / "python3.11")
    assert info["include_dir"] == str(root / "install" / "include" / "python3.11")


def test_sdk_interpreter_refuses_a_recorded_path_outside_the_sdk(tmp_path):
    """验证 SDK 元数据中的解释器路径不能逃出 SDK 根目录。"""
    from builder import pbs

    root = tmp_path / "sdk"
    (root / "install").mkdir(parents=True)
    try:
        pbs._sdk_interpreter(root, _windows_target(), {"python_exe": "../../etc/passwd"})
    except RuntimeError as exc:
        assert "python_exe" in str(exc)
    else:
        raise AssertionError("a recorded path escaping the SDK must not be used")


def test_sdk_include_refuses_an_ambiguous_tree(tmp_path):
    """验证无明确元数据时多个头文件候选导致明确歧义错误。

    Four Python.h directories used to be resolved by picking matches[0]."""
    from builder import pbs

    root = tmp_path / "sdk"
    for name in ("a", "b"):
        (root / name).mkdir(parents=True)
        (root / name / "Python.h").write_text("", encoding="utf-8")
    try:
        pbs._sdk_include(root, {})
    except RuntimeError as exc:
        assert "several Python.h" in str(exc)
    else:
        raise AssertionError("an ambiguous Python.h search must fail instead of guessing")


def test_best_sdk_follows_the_runtime_build_flavour():
    """验证 SDK 的共享或静态构建类型与运行时一致。

    Windows releases of that era shipped shared-pgo and static-noopt SDKs under
    names that sort the static one first. Extension modules link the versioned
    import library, which only the shared flavour carries."""
    from builder.pbs import _best_sdk, release_assets

    assets = release_assets(_checksums(
        "cpython-3.10.11+20230507-x86_64-pc-windows-msvc-shared-pgo-full.tar.zst",
        "cpython-3.10.11+20230507-x86_64-pc-windows-msvc-static-noopt-full.tar.zst",
    ), "20230507")
    shared_runtime = "cpython-3.10.11+20230507-x86_64-pc-windows-msvc-shared-install_only.tar.gz"
    static_runtime = "cpython-3.10.11+20230507-x86_64-pc-windows-msvc-static-install_only.tar.gz"

    assert _best_sdk(assets, shared_runtime).name.endswith("-shared-pgo-full.tar.zst")
    assert _best_sdk(assets, static_runtime).name.endswith("-static-noopt-full.tar.zst")

    try:
        _best_sdk([assets[1]], shared_runtime)
    except RuntimeError as exc:
        assert "shared" in str(exc)
    else:
        raise AssertionError("a flavoured runtime without a matching SDK must fail loudly")


def test_best_sdk_keeps_pgo_lto_when_the_runtime_records_no_flavour():
    """验证运行时未标明构建类型时优先保留 PGO 和 LTO 的 SDK。"""
    from builder.pbs import _best_sdk, release_assets

    assets = release_assets(_checksums(
        "cpython-3.11.13+20251007-aarch64-apple-darwin-full.tar.zst",
        "cpython-3.11.13+20251007-aarch64-apple-darwin-pgo+lto-full.tar.zst",
    ), "20251007")
    runtime = "cpython-3.11.13+20251007-aarch64-apple-darwin-install_only_stripped.tar.gz"
    assert _best_sdk(assets, runtime).name.endswith("-pgo+lto-full.tar.zst")


def test_windows_metadata_resolution_pairs_a_shared_sdk_with_a_shared_runtime(tmp_path, monkeypatch):
    """验证 Windows 共享运行时不会搭配静态 SDK。"""
    from builder import pbs
    from builder.pbs import PBS_RELEASE_URL, metadata_key, resolve_pbs_inputs

    target = _windows_target()
    runtime_name = "cpython-3.10.11+20230507-x86_64-pc-windows-msvc-shared-install_only.tar.gz"
    runtime_url = "https://github.com/astral-sh/python-build-standalone/releases/download/20230507/" + runtime_name
    metadata = {metadata_key(target, "3.10.11"): {"url": runtime_url, "sha256": "runtime"}}

    monkeypatch.setattr(pbs, "_METADATA_CACHE", tmp_path / "uv-download-metadata.json")

    def fetch(url):
        """按请求返回包含不同构建类型的测试资产记录。"""
        if url in pbs.PBS_RUNTIME_METADATA_URLS:
            return metadata
        if url == PBS_RELEASE_URL.format(tag="20230507") + "/SHA256SUMS":
            return _checksums(
                "cpython-3.10.11+20230507-x86_64-pc-windows-msvc-shared-pgo-full.tar.zst",
                "cpython-3.10.11+20230507-x86_64-pc-windows-msvc-static-noopt-full.tar.zst",
            )
        raise AssertionError(url)

    result = resolve_pbs_inputs(fetch, "", target, "3.10.11", fetch_text=fetch)
    assert result.runtime.name == runtime_name
    assert result.sdk.name.endswith("-shared-pgo-full.tar.zst")


def test_windows_embeddable_asset_uses_official_architecture_names():
    """验证 Windows 嵌入式运行时下载名符合官方架构命名。"""
    from builder.pbs import windows_embed_asset
    from builder.config import TARGETS

    for arch, suffix in (("x86", "win32"), ("x86_64", "amd64"), ("arm64", "arm64")):
        asset = windows_embed_asset(TARGETS[f"windows-{arch}"], "3.13.5")
        assert asset.name == f"python-3.13.5-embed-{suffix}.zip"
        assert asset.url == f"https://www.python.org/ftp/python/3.13.5/{asset.name}"


def test_windows_embed_archive_is_checked_before_install(tmp_path, monkeypatch):
    """验证官方嵌入式归档校验后安装并生成正确路径配置。"""
    from builder import runtime
    from builder.config import TARGETS

    target = TARGETS["windows-x86_64"]
    out = tmp_path / "runtime"
    cache = tmp_path / "cache"
    monkeypatch.setattr(runtime, "target_runtime_dir", lambda _: out)
    monkeypatch.setattr(runtime, "CACHE", cache)
    monkeypatch.setattr(runtime, "python_version", lambda: "3.13.5")
    def download_fixture(url, destination):
        """复制测试 ZIP 到下载目标，避免访问外部服务。"""
        destination.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(destination, "w") as archive:
            archive.writestr("LICENSE.txt", b"license")
            archive.writestr("python313.dll", b"dll")
            archive.writestr("python3.dll", b"stable abi")
            archive.writestr("python313.zip", b"stdlib")
            archive.writestr("python313._pth", "python313.zip\n.\n")
            archive.writestr("_socket.pyd", b"extension")
            archive.writestr("python.exe", b"python")
    monkeypatch.setattr(runtime, "download", download_fixture)
    result = runtime.ensure_windows_embed_runtime(target)
    assert result == out
    assert (out / "_socket.pyd").is_file()
    assert (out / "python313.zip").is_file()
    assert (out / "python313._pth").read_text() == "python313.zip\n.\n"
    assert not (out / "Lib").exists()
    marker = json.loads((out / runtime.RUNTIME_MARKER).read_text())
    assert marker["source"] == "python.org"
    assert marker["sha256"] == runtime.sha256(cache / "python.org" / "3.13.5" / target.key / marker["asset"])


def test_windows_embed_archive_rejects_path_traversal_without_writing(tmp_path, monkeypatch):
    """验证含路径穿越成员的嵌入式归档在写入前被拒绝。"""
    from builder import runtime
    from builder.config import TARGETS

    out = tmp_path / "runtime"
    monkeypatch.setattr(runtime, "target_runtime_dir", lambda _: out)
    monkeypatch.setattr(runtime, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(runtime, "python_version", lambda: "3.13.5")
    def download_fixture(url, destination):
        """提供含越界路径的测试 ZIP。"""
        destination.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(destination, "w") as archive:
            archive.writestr("../escape", b"bad")
    monkeypatch.setattr(runtime, "download", download_fixture)
    with pytest.raises(RuntimeError, match="Unsafe embed archive path"):
        runtime.ensure_windows_embed_runtime(TARGETS["windows-x86_64"])
    assert not out.exists()
    assert not (tmp_path / "escape").exists()


def test_windows_embed_version_without_official_zip_fails_with_the_version(tmp_path, monkeypatch):
    """验证不存在的官方嵌入式版本给出包含版本号的错误。"""
    import urllib.error

    from builder import runtime
    from builder.config import TARGETS

    target = TARGETS["windows-arm64"]
    monkeypatch.setattr(runtime, "target_runtime_dir", lambda _: tmp_path / "runtime")
    monkeypatch.setattr(runtime, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(runtime, "python_version", lambda: "3.11.13")

    def download_missing(url, destination):
        """模拟官方目标版本下载地址不存在。"""
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)

    monkeypatch.setattr(runtime, "download", download_missing)
    with pytest.raises(RuntimeError, match="3.11.13.*no official embeddable ZIP.*windows-arm64"):
        runtime.ensure_windows_embed_runtime(target)


def test_pbs_runtime_reuses_the_sdk_install_tree_of_a_full_build(tmp_path, monkeypatch):
    """验证完整 PBS 构建仅复制 install 树为运行时，不带入构建材料。

    Old releases publish a .tar.zst full build as both runtime and SDK.

    ``ensure_pbs_sdk`` already unpacks it with a zstd-capable tar. Reusing its
    ``install/`` tree keeps the runtime path away from ``tarfile``, which only
    reads gzip, and avoids extracting the same archive twice.
    """
    from builder import pbs, runtime
    from builder.config import TARGETS

    target = TARGETS["macos-x86_64"]
    out = tmp_path / "runtime"
    sdk = tmp_path / "sdk"
    (sdk / "install" / "bin").mkdir(parents=True)
    (sdk / "install" / "bin" / "python3.8").write_text("", encoding="utf-8")
    (sdk / "install" / "lib" / "python3.8").mkdir(parents=True)
    (sdk / "install" / "lib" / "python3.8" / "os.py").write_text("", encoding="utf-8")
    (sdk / "build").mkdir()
    (sdk / "build" / "object.obj").write_text("", encoding="utf-8")
    asset = pbs.PBSAsset(
        "cpython-3.8.10-x86_64-apple-darwin-pgo+lto-20210506T0943.tar.zst",
        "https://example.invalid/full.tar.zst",
    )
    monkeypatch.setattr(runtime, "target_runtime_dir", lambda _: out)
    monkeypatch.setattr(runtime, "python_version", lambda: "3.8.10")
    monkeypatch.setattr(runtime, "resolve_inputs", lambda _: pbs.PBSInputs("20210506", asset, asset, "metadata-full"))
    (sdk / pbs.SDK_MARKER).write_text(json.dumps({"sha256": "a" * 64}))
    monkeypatch.setattr(runtime, "ensure_pbs_sdk", lambda _: sdk)
    monkeypatch.setattr(runtime, "download", lambda *_: pytest.fail("must not unpack the full build again"))

    assert runtime.ensure_pbs_runtime(target) == out
    assert (out / "bin" / "python3.8").is_file()
    assert not (out / "install").exists()
    assert not (out / "build").exists()
    marker = json.loads((out / runtime.RUNTIME_MARKER).read_text(encoding="utf-8"))
    assert marker["asset"] == asset.name
    assert marker["sha256"] == "a" * 64


def test_sdk_include_uses_recorded_directory_when_multiple_headers_exist(tmp_path):
    """SDK 元数据指定目录时，其他 Python.h 副本不应制造歧义。"""
    from builder.pbs import _sdk_include
    include = tmp_path / 'install/include/python3.13'
    include.mkdir(parents=True)
    (include / 'Python.h').touch()
    (tmp_path / 'other').mkdir()
    (tmp_path / 'other/Python.h').touch()
    assert _sdk_include(tmp_path, {'python_paths': {'include': 'install/include/python3.13'}}) == include


def test_locked_resolution_uses_archive_records_without_metadata(monkeypatch):
    """冷缓存锁定解析直接使用归档 URL 和摘要，不能重新询问上游版本。"""
    from builder import pbs
    target = _target()
    records = {
        'runtime': dict(tag='20250723', asset='runtime.tar.gz', url='https://example.invalid/runtime', sha256='a' * 64),
        'sdk': dict(tag='20250723', asset='sdk.tar.zst', url='https://example.invalid/sdk', sha256='b' * 64),
    }
    monkeypatch.setattr(pbs, 'locked_input', lambda target, label: records[label])
    monkeypatch.setattr(pbs, 'resolve_pbs_inputs', lambda *a, **k: pytest.fail('must not resolve locked input'))
    inputs = pbs.resolve_inputs(target)
    assert inputs.runtime.url == records['runtime']['url']
    assert inputs.sdk.sha256 == records['sdk']['sha256']
    assert inputs.tag == '20250723'


def test_locked_runtime_cold_cache_verifies_archive_before_extracting(tmp_path, monkeypatch):
    """冷缓存按锁 URL 获取真实 tar 并校验摘要，篡改输入不得进入 runtime。"""
    import hashlib
    import tarfile
    from builder import runtime, pbs
    target = _target()
    archive = tmp_path / 'source.tar.gz'
    with tarfile.open(archive, 'w:gz') as stream:
        member = tarfile.TarInfo('python/bin/python3.13')
        member.size = 7
        stream.addfile(member, io.BytesIO(b'runtime'))
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    record = dict(asset='runtime.tar.gz', url='https://example.invalid/locked-runtime', sha256=digest,
                  tag='20250723', python='3.13.5', target=target.key)
    output = tmp_path / 'runtime'
    monkeypatch.setattr(runtime, 'CACHE', tmp_path / 'cache')
    monkeypatch.setattr(runtime, 'target_runtime_dir', lambda _: output)
    monkeypatch.setattr(runtime, 'python_version', lambda: '3.13.5')
    monkeypatch.setattr(runtime, 'pbs_release', lambda: '')
    monkeypatch.setattr(runtime, 'locked_input', lambda target, label: record)
    monkeypatch.setattr(runtime, 'resolve_inputs', lambda _: pbs.PBSInputs(record['tag'], pbs.PBSAsset(record['asset'], record['url'], digest), None, 'lock'))
    downloads = []
    def download(url, destination):
        downloads.append(url)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(archive.read_bytes())
    monkeypatch.setattr(runtime, 'download', download)
    assert runtime.ensure_pbs_runtime(target) == output
    assert (output / 'bin/python3.13').read_bytes() == b'runtime'
    assert downloads == [record['url']]
    marker = json.loads((output / runtime.RUNTIME_MARKER).read_text())
    assert marker['sha256'] == digest
