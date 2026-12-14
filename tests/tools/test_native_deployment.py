#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_native_deployment.py
@时间    :2026/11/05 14:55:45
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证原生库闭包、架构和重定位。
'''

from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from builder.config import TARGETS
from builder import egg
from builder.native import bundle, deps


def _elf(path: Path, machine: int = 62, file_type: int = 3) -> Path:
    """构造指定架构和文件类型的 ELF 头，用于不依赖宿主平台的扫描测试。"""
    data = bytearray(64)
    data[:6] = b"\x7fELF\x02\x01"
    data[16:18] = file_type.to_bytes(2, "little")
    data[18:20] = machine.to_bytes(2, "little")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _macho(path: Path, file_type: int = 6) -> Path:
    """构造指定 CPU 与文件类型的 Mach-O 测试映像。"""
    data = bytearray(32)
    data[:4] = bytes.fromhex("cffaedfe")
    data[4:8] = (0x0100000C).to_bytes(4, "little")
    data[12:16] = file_type.to_bytes(4, "little")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _fat_macho(path: Path, slices: list[bytes], endian: str = ">", fat64: bool = False) -> Path:
    """构造包含多个架构切片的通用 Mach-O 测试映像。"""
    magic = 0xCAFEBABF if fat64 else 0xCAFEBABE
    table = bytearray(struct.pack(endian + "II", magic, len(slices)))
    # Headers beyond the initial read exercise slice seeking, not accidental
    # parsing of bytes already read as part of the fat header.
    offset = 8192
    payload = bytearray(offset)
    for cpu, content in zip((0x01000007, 0x0100000C), slices):
        fields = (cpu, 0, offset, len(content), 0)
        table += struct.pack(endian + ("IIQQII" if fat64 else "IIIII"), *(fields + (0,) if fat64 else fields))
        payload.extend(content)
        offset += len(content)
    payload[:len(table)] = table
    path.write_bytes(payload)
    return path


def _pe(path: Path, imports=(), machine: int = 0x8664) -> Path:
    """构造指定机器类型的最小 PE 测试映像。

    A PE32+ image with real import descriptors, readable without host tools."""
    pe = 0x80
    optional = pe + 24
    table = optional + 0xF0
    data = bytearray(4096)
    data[:2] = b"MZ"
    data[0x3C:0x40] = pe.to_bytes(4, "little")
    data[pe:pe + 4] = b"PE\0\0"
    data[pe + 4:pe + 6] = machine.to_bytes(2, "little")
    data[pe + 6:pe + 8] = (1).to_bytes(2, "little")
    data[pe + 20:pe + 22] = (0xF0).to_bytes(2, "little")
    data[optional:optional + 2] = (0x20B).to_bytes(2, "little")
    data[optional + 120:optional + 124] = (0x1000).to_bytes(4, "little")
    data[table:table + 8] = b".idata\0\0"
    data[table + 12:table + 16] = (0x1000).to_bytes(4, "little")
    data[table + 16:table + 20] = (0xE00).to_bytes(4, "little")
    data[table + 20:table + 24] = (0x200).to_bytes(4, "little")
    text_offset = 0x400
    for index, name in enumerate(imports):
        descriptor = 0x200 + index * 20
        rva = 0x1000 + text_offset - 0x200
        data[descriptor + 12:descriptor + 16] = rva.to_bytes(4, "little")
        encoded = name.encode("ascii") + b"\0"
        data[text_offset:text_offset + len(encoded)] = encoded
        text_offset += len(encoded)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


@pytest.fixture
def closure_workspace(tmp_path, monkeypatch):
    """隔离原生依赖配置并创建依赖闭包测试目录。"""
    root = tmp_path / "Upper"
    (root / "site-packages").mkdir(parents=True)
    monkeypatch.setattr(bundle, "work_dir", lambda: tmp_path / "build")
    monkeypatch.setattr(bundle, "app_name", lambda: "Upper")
    monkeypatch.setattr(bundle, "optimize_config", lambda: {})
    # These graph tests use header-only files, not executable host libraries.
    monkeypatch.setattr(bundle, "linux_host_libraries", lambda target: {})
    monkeypatch.setattr(bundle, "_relocate_linux_dependencies", lambda dependencies, copied: None)
    # Exercise the portable PE parser even on Windows hosts with dumpbin.
    monkeypatch.setattr(deps, "_dumpbin_dependencies", lambda path, env=None: [])
    return root


@pytest.mark.parametrize("tool,output", [
    ("readelf", " 0x1 (NEEDED) Shared library: [libdemo.so.1]\n 0xf (RPATH) Library rpath: [$ORIGIN/old]\n"),
    ("objdump", " NEEDED libdemo.so.1\n RPATH $ORIGIN/old\n"),
])
def test_elf_dynamic_entries_preserve_dependency_and_path_tags(tmp_path, monkeypatch, tool, output):
    """验证 ELF 解析区分 NEEDED、RPATH 等动态标签。"""
    from types import SimpleNamespace

    monkeypatch.setattr(deps.shutil, "which", lambda name: name if name == tool else None)
    monkeypatch.setattr(deps.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout=output))
    assert deps.elf_dynamic_entries(tmp_path / "library") == [
        ("NEEDED", "libdemo.so.1"), ("RPATH", "$ORIGIN/old"),
    ]


def test_linux_host_cache_filters_foreign_architectures_and_system_libraries(tmp_path, monkeypatch):
    """验证宿主动态库缓存排除异架构和应由系统提供的库。"""
    from types import SimpleNamespace

    target = TARGETS["linux-x86_64"]
    native = _elf(tmp_path / "native" / "libdemo.so.1")
    foreign = _elf(tmp_path / "foreign" / "libdemo.so.1", machine=183)
    optimized = _elf(tmp_path / "x86-64-v3" / "libdemo.so.1")
    libc = _elf(tmp_path / "libc.so.6")
    monkeypatch.setattr(deps, "host_target", lambda: target)
    monkeypatch.setattr(deps.shutil, "which", lambda *args, **kwargs: "ldconfig")
    output = (f'libdemo.so.1 (libc6, hwcap: "x86-64-v3") => {optimized}\n'
              f"libdemo.so.1 (libc6) => {foreign}\nlibdemo.so.1 (libc6) => {native}\nlibc.so.6 (libc6) => {libc}\n")
    monkeypatch.setattr(deps.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout=output))
    assert deps.linux_host_libraries(target) == {"libdemo.so.1": native}


def test_linux_cross_build_never_reads_host_loader_cache(monkeypatch):
    """验证交叉构建不使用主机动态库缓存补齐目标依赖。"""
    monkeypatch.setattr(deps, "host_target", lambda: TARGETS["linux-arm64"])
    monkeypatch.setattr(deps.subprocess, "run", lambda *args, **kwargs: pytest.fail("queried foreign host"))
    assert deps.linux_host_libraries(TARGETS["linux-x86_64"]) == {}


def test_linux_xcb_session_libraries_are_host_dependencies(closure_workspace, monkeypatch):
    """验证 XCB 会话基础库作为宿主依赖，不复制进入应用。"""
    root = closure_workspace
    _elf(root / "site-packages" / "libQt6XcbQpa.so.6")
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: ["libICE.so.6", "libSM.so.6"])
    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])
    assert result == []


def test_linux_closure_bundles_host_dependencies_transitively(closure_workspace, monkeypatch):
    """验证依赖闭包递归复制非系统共享库并保留系统库边界。"""
    root = closure_workspace
    owner = _elf(root / "site-packages" / "module.so")
    host = root.parent / "host"
    middle = _elf(host / "libmiddle.so.1")
    leaf = _elf(host / "libleaf.so.2")
    monkeypatch.setattr(bundle, "linux_host_libraries", lambda target: {middle.name: middle, leaf.name: leaf})
    graph = {owner.name: [middle.name], middle.name: [leaf.name], leaf.name: ["libc.so.6"]}
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: graph.get(path.name, []))
    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])
    assert [(item.owner.name, item.resolved.name) for item in result] == [
        (owner.name, middle.name), (middle.name, leaf.name),
    ]
    assert (owner.parent / middle.name).read_bytes() == middle.read_bytes()
    assert (owner.parent / leaf.name).read_bytes() == leaf.read_bytes()
    assert not (owner.parent / "libc.so.6").exists()


@pytest.mark.parametrize("tag,force", [("RPATH", ["--force-rpath"]), ("RUNPATH", [])])
def test_linux_relocation_appends_paths_without_changing_existing_tag(tmp_path, monkeypatch, tag, force):
    """验证追加相对搜索路径时保留原 RPATH 或 RUNPATH 类型。"""
    owner = tmp_path / "libowner.so.1"
    copied = tmp_path / "deps" / "libchild.so.2"
    calls = []
    monkeypatch.setattr(bundle.shutil, "which", lambda name: "patchelf")
    monkeypatch.setattr(bundle, "elf_dynamic_entries", lambda path: [(tag, "$ORIGIN/old")] if path == owner else [])
    monkeypatch.setattr(bundle.subprocess, "run", lambda command, **kwargs: calls.append(command))
    bundle._relocate_linux_dependencies([deps.Dependency(owner, copied.name, copied, False)], {copied})
    assert calls == [["patchelf", *force, "--set-rpath", "$ORIGIN/old:$ORIGIN/deps", str(owner)]]


def test_linux_relocation_leaves_self_contained_wheel_paths_untouched(tmp_path, monkeypatch):
    """验证 wheel 已能独立加载依赖时不改写其搜索路径。"""
    monkeypatch.setattr(bundle.subprocess, "run", lambda *args, **kwargs: pytest.fail("modified a self-contained wheel"))
    bundle._relocate_linux_dependencies([], set())


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="requires native ELF tools")
def test_linux_bundled_external_chain_loads_after_removing_source(tmp_path, monkeypatch):
    """编译真实依赖链并移除原位置，验证发布副本仍能动态加载。"""
    from builder.config import host_target

    required = ("cc", "patchelf", "readelf")
    if not all(shutil.which(tool) for tool in required):
        pytest.skip("requires cc, patchelf and readelf")
    root = tmp_path / "package"
    site = root / "site-packages"
    host = tmp_path / "host"
    site.mkdir(parents=True)
    host.mkdir()
    leaf = host / "libfixture_leaf.so.1"
    middle = host / "libfixture_middle.so.1"
    owner = site / "module.so"
    for output, code, links in [
        (leaf, "int fixture_leaf(void) { return 7; }", []),
        (middle, "int fixture_leaf(void); int fixture_middle(void) { return fixture_leaf(); }", ["-l:" + leaf.name]),
        (owner, "int fixture_middle(void); int application(void) { return fixture_middle(); }", ["-l:" + middle.name, "-Wl,-rpath,$ORIGIN/old"]),
    ]:
        source = output.with_suffix(".c")
        source.write_text(code, encoding="utf-8")
        subprocess.run(["cc", "-shared", "-fPIC", str(source), "-L" + str(host), *links,
                        "-Wl,-soname," + output.name, "-o", str(output)], check=True, timeout=10)
    monkeypatch.setattr(bundle, "work_dir", lambda: tmp_path / "build")
    monkeypatch.setattr(bundle, "app_name", lambda: "Upper")
    monkeypatch.setattr(bundle, "optimize_config", lambda: {})
    monkeypatch.setattr(bundle, "linux_host_libraries", lambda target: {leaf.name: leaf, middle.name: middle})
    bundle.bundle_native_dependencies(root, host_target())
    assert ("RUNPATH", "$ORIGIN/old:$ORIGIN") in deps.elf_dynamic_entries(owner)
    host.rename(tmp_path / "hidden-host")
    script = "import ctypes,sys; assert ctypes.CDLL(sys.argv[1]).application() == 7"
    subprocess.run([sys.executable, "-I", "-c", script, str(owner)], check=True, cwd=tmp_path, timeout=10)


def test_native_discovery_uses_target_format_instead_of_filename_suffix(tmp_path):
    """验证原生文件发现依据目标二进制格式，而非后缀猜测。"""
    expected = [
        _elf(tmp_path / "extension.so"),
        _elf(tmp_path / "libdemo.so.1"),
        _elf(tmp_path / "libdemo.so.1.2"),
        _elf(tmp_path / "helper"),
    ]
    _pe(tmp_path / "foreign.so")
    (tmp_path / "data.so").write_text("ordinary data", encoding="utf-8")
    _elf(tmp_path / "symbols.dSYM" / "Contents" / "Resources" / "DWARF" / "helper")

    assert bundle._native_files(tmp_path, TARGETS["linux-x86_64"]) == sorted(expected)


def test_native_discovery_skips_relocatable_objects(tmp_path):
    """验证可重定位目标文件不被当成可加载动态库。"""
    elf_object = _elf(tmp_path / "config" / "python.o", file_type=1)
    macho_object = _macho(tmp_path / "config" / "python-mac.o", file_type=1)
    macho_library = _macho(tmp_path / "libpython.dylib")

    from builder.native.inspect import inspect

    assert inspect(elf_object).loadable is False
    assert inspect(macho_object).loadable is False
    assert bundle._native_files(tmp_path, TARGETS["linux-x86_64"]) == []
    assert bundle._native_files(tmp_path, TARGETS["macos-arm64"]) == [macho_library]


@pytest.mark.parametrize("endian,fat64", [(">", False), ("<", False), (">", True), ("<", True)])
def test_native_discovery_checks_universal_slices(tmp_path, endian, fat64):
    """验证通用 Mach-O 各切片可加载，排除对象文件和 bitcode。"""
    from builder.native.inspect import inspect, verify_arch

    obj = _macho(tmp_path / "object", file_type=1).read_bytes()
    dylib = _macho(tmp_path / "library").read_bytes()
    bitcode = b"\xde\xc0\x17\x0b" + bytes(28)
    objects = _fat_macho(tmp_path / "python.o", [obj, obj], endian, fat64)
    bitcodes = _fat_macho(tmp_path / "lto.o", [bitcode, bitcode], endian, fat64)
    library = _fat_macho(tmp_path / "universal.dylib", [dylib, dylib], endian, fat64)

    assert not inspect(objects).loadable
    assert not inspect(bitcodes).loadable
    assert inspect(library).loadable
    assert verify_arch(library, TARGETS["macos-arm64"]).arch == "universal"
    found = bundle._native_files(tmp_path, TARGETS["macos-arm64"])
    assert objects not in found and bitcodes not in found and library in found


@pytest.mark.parametrize("data", [bytes.fromhex("cffaedfe"), bytes.fromhex("cafebabe00000002")])
def test_native_discovery_ignores_truncated_headers(tmp_path, data):
    """验证截断二进制头不会造成误识别或扫描崩溃。"""
    (tmp_path / "truncated").write_bytes(data)
    assert bundle._native_files(tmp_path, TARGETS["macos-arm64"]) == []


@pytest.mark.parametrize("name", ["libssl.so.3", "libcrypto.so.3", "libsqlite3.so.0", "libbz2.so.1.0"])
def test_linux_stdlib_dependencies_still_require_a_complete_runtime(closure_workspace, monkeypatch, name):
    """验证标准库扩展缺少非系统依赖时必须失败。"""
    library = _elf(closure_workspace / "runtime" / "lib" / "python3.13" / "lib-dynload" / "module.so")
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: [name] if path == library else [])
    with pytest.raises(RuntimeError, match=name):
        bundle.bundle_native_dependencies(closure_workspace, TARGETS["linux-x86_64"])


def test_linux_e2e_fixture_copies_transitive_libraries_with_relative_rpaths(tmp_path, monkeypatch):
    """验证 E2E 运行时补齐 SSL 依赖链并写入相对 RPATH。"""
    from types import SimpleNamespace
    import test_e2e_local as e2e

    runtime = tmp_path / "runtime"
    extension = _elf(runtime / "lib" / "python3.13" / "lib-dynload" / "_ssl.so")
    host = tmp_path / "host libs"
    ssl = _elf(host / "libssl.so.3")
    crypto = _elf(host / "libcrypto.so.3")
    calls = []

    def run(command, **kwargs):
        """记录路径改写命令并模拟 ldd 返回的依赖链。"""
        calls.append(command)
        if command[0] == "ldd":
            assert kwargs["env"]["LD_LIBRARY_PATH"].startswith(str(host / "lib"))
        return SimpleNamespace(stdout=f"libssl.so.3 => {ssl} (0x1)\n"
                                     f"libcrypto.so.3 => {crypto} (0x2)\n"
                                     "libc.so.6 => /lib/libc.so.6 (0x3)\n")

    monkeypatch.setattr(e2e.subprocess, "run", run)
    e2e._complete_linux_runtime(runtime, TARGETS["linux-x86_64"], host)

    assert (runtime / "lib" / ssl.name).read_bytes() == ssl.read_bytes()
    assert (runtime / "lib" / crypto.name).read_bytes() == crypto.read_bytes()
    assert not (runtime / "lib" / "libc.so.6").exists()
    assert ["patchelf", "--set-rpath", "$ORIGIN/../..", str(extension)] in calls
    assert ["patchelf", "--set-rpath", "$ORIGIN", str(runtime / "lib" / ssl.name)] in calls


def test_linux_e2e_fixture_reports_missing_host_dependencies(tmp_path, monkeypatch):
    """验证 E2E 运行时构造遇到缺失宿主库时提供明确诊断。"""
    from types import SimpleNamespace
    import test_e2e_local as e2e

    _elf(tmp_path / "lib" / "python3.13" / "lib-dynload" / "_ssl.so")
    monkeypatch.setattr(e2e.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout="libssl.so.3 => not found\n"))
    with pytest.raises(RuntimeError, match="E2E host runtime dependency missing.*libssl"):
        e2e._complete_linux_runtime(tmp_path, TARGETS["linux-x86_64"], tmp_path)


def test_scan_tree_checks_versioned_elf_dependencies(tmp_path, monkeypatch):
    """验证带版本号后缀的 ELF 文件也参与未解析依赖检查。"""
    library = _elf(tmp_path / "libdemo.so.2")
    monkeypatch.setattr(deps, "dependency_names", lambda path, env: ["libmissing.so.1"])

    result = deps.scan_tree(tmp_path, TARGETS["linux-x86_64"])

    assert [(item.owner, item.name, item.external) for item in result] == [
        (library, "libmissing.so.1", True),
    ]


@pytest.mark.skipif(os.name == "nt", reason="symlink creation needs Windows developer mode")
def test_resolver_preserves_soname_symlink_alias(tmp_path):
    """验证 SONAME 符号链接及实际文件名都解析到同一动态库。"""
    actual = _elf(tmp_path / "libdemo.so.1.2")
    (tmp_path / "libdemo.so.1").symlink_to(actual.name)

    resolver = deps.DependencyResolver([tmp_path])

    assert resolver.resolve("libdemo.so.1") == actual.resolve()
    assert resolver.resolve("libdemo.so.1.2") == actual.resolve()


@pytest.mark.skipif(os.name == "nt", reason="symlink creation needs Windows developer mode")
def test_closure_accepts_a_symlinked_package_root(closure_workspace, monkeypatch):
    """验证应用根目录为符号链接时仍正确判断依赖是否已在包内。"""
    root = closure_workspace
    _elf(root / "site-packages" / "module.so")
    alias = root.with_name("linked-package")
    alias.symlink_to(root, target_is_directory=True)
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: ["libmissing.so.1"])

    with pytest.raises(RuntimeError, match=r"site-packages[/\\]module.so: libmissing.so.1"):
        bundle.bundle_native_dependencies(alias, TARGETS["linux-x86_64"])


def test_closure_follows_dependencies_already_inside_package(closure_workspace, monkeypatch):
    """验证包内依赖仍继续递归解析其下游依赖。"""
    root = closure_workspace
    parent = _elf(root / "site-packages" / "module.so")
    middle = _elf(root / "runtime" / "lib" / "libmiddle.so.1")
    child = _elf(root / "resources" / "libchild.so.2")
    graph = {
        parent: ["libmiddle.so.1"],
        middle: ["libchild.so.2"],
        child: ["libmissing.so.3"],
    }
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: graph.get(path, []))

    with pytest.raises(RuntimeError, match=r"resources[/\\]libchild.so.2: libmissing.so.3"):
        bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])


def test_closure_reuses_a_shared_external_library(closure_workspace, monkeypatch):
    """验证多个模块依赖同一外部库时复用一次复制结果。"""
    root = closure_workspace
    first = _elf(root / "site-packages" / "first.so")
    second = _elf(root / "site-packages" / "second.so")
    external = _elf(root.parent / "external" / "libshared.so")
    graph = {first: [str(external)], second: [str(external)]}
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: graph.get(path, []))

    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])

    copied = root / "site-packages" / external.name
    assert copied.read_bytes() == external.read_bytes()
    assert [(item.owner, item.resolved) for item in result] == [
        (first, copied), (second, copied),
    ]


@pytest.mark.skipif(os.name == "nt", reason="symlink creation needs Windows developer mode")
def test_linux_closure_copies_external_library_under_its_load_name(closure_workspace, monkeypatch):
    """验证动态库按加载名称落盘，而不是只用解析后的实际文件名。"""
    root = closure_workspace
    module = _elf(root / "site-packages" / "module.so")
    external = _elf(root.parent / "external" / "libdevice.so.1.2")
    load_name = external.with_name("libdevice.so.1")
    load_name.symlink_to(external.name)
    monkeypatch.setattr(
        bundle, "dependency_names",
        lambda path, env: [str(load_name)] if path == module else [],
    )

    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])

    copied = module.parent / load_name.name
    assert copied.is_file()
    assert copied.read_bytes() == external.read_bytes()
    assert [(item.owner, item.name, item.resolved) for item in result] == [
        (module, str(load_name), copied),
    ]
    assert not (module.parent / external.name).exists()


def test_closure_rejects_different_libraries_with_the_same_basename(closure_workspace, monkeypatch):
    """验证同名但内容不同的动态库冲突不会被静默覆盖。"""
    root = closure_workspace
    first = _elf(root / "site-packages" / "first.so")
    second = _elf(root / "site-packages" / "second.so")
    external = _elf(root.parent / "external" / "libshared.so")
    conflicting = _elf(root.parent / "other" / "libshared.so")
    conflicting.write_bytes(conflicting.read_bytes() + b"different build")
    graph = {first: [str(external)], second: [str(conflicting)]}
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: graph.get(path, []))

    with pytest.raises(RuntimeError, match="Native dependency basename collision"):
        bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])


@pytest.mark.parametrize("name", ["vcruntime140.dll", "VCRUNTIME140_1.dll"])
def test_vc_runtime_is_a_required_bundle_dependency(closure_workspace, name):
    """验证 VC 运行库属于必须随应用分发的依赖。"""
    root = closure_workspace
    _pe(root / "site-packages" / "extension.pyd", [name])

    assert not deps._system_dependency(name, TARGETS["windows-x86_64"])
    with pytest.raises(RuntimeError, match=name):
        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])


def test_windows_installer_apis_are_system_provided(closure_workspace):
    """验证 Windows 安装器系统 API 不被误判为缺失外部 DLL。

    CPython 3.8-3.12 ship ``_msi.pyd`` in the embeddable runtime.

    It imports ``msi.dll`` and ``Cabinet.dll`` from System32. Treating those as
    wheel payload makes every Windows package with those Python lines fail the
    native closure even though the OS provides both libraries.
    """
    root = closure_workspace
    _pe(root / "runtime" / "_msi.pyd", ["msi.dll", "Cabinet.dll"])

    assert bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"]) == []



def test_windows_color_management_is_system_provided(closure_workspace):
    """Qt 6.12 的色彩系统依赖由 Windows 提供，未知相似名称仍必须报错。"""
    root = closure_workspace
    plugin = root / "site-packages" / "PySide6" / "plugins" / "platforms" / "qwindows.dll"
    _pe(plugin, ["MSCMS.dll"])
    assert bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"]) == []
    assert not deps._system_dependency("mscms.dll", TARGETS["linux-x86_64"])
    _pe(plugin, ["mscms-private.dll"])
    with pytest.raises(RuntimeError, match="mscms-private.dll"):
        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])


def test_closure_resolves_vc_runtime_from_bundled_python(closure_workspace):
    """验证依赖解析可以复用已随 Python 分发的 VC 运行库。"""
    root = closure_workspace
    extension = _pe(root / "site-packages" / "extension.pyd", ["VCRUNTIME140.dll"])
    runtime = _pe(root / "runtime" / "vcruntime140.dll", ["KERNEL32.dll"])

    result = bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])

    assert [(item.owner, item.name, item.resolved) for item in result] == [
        (extension, "VCRUNTIME140.dll", runtime),
    ]


def test_runtime_libraries_are_closure_roots(closure_workspace):
    """验证运行时目录内原生库也作为依赖闭包的扫描起点。"""
    root = closure_workspace
    _pe(root / "runtime" / "python313.dll", ["VCRUNTIME140.dll"])

    with pytest.raises(RuntimeError, match=r"runtime[/\\]python313.dll: VCRUNTIME140.dll"):
        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])


def test_foreign_arch_runtime_is_rejected_without_validating_tool_stubs(closure_workspace):
    """验证正式运行时参与架构检查，同时跳过无关工具桩。"""
    root = closure_workspace
    _pe(root / "runtime" / "Lib" / "venv" / "scripts" / "python.exe", machine=0x14C)
    _pe(root / "runtime" / "vcruntime140.dll", machine=0x14C)

    with pytest.raises(RuntimeError, match=r"vcruntime140.dll: x86, expected x86_64"):
        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])

    (root / "runtime" / "vcruntime140.dll").unlink()
    assert bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"]) == []


@pytest.mark.parametrize("native_name", ["libdevice.so.1", "device-helper"])
def test_egg_leaves_native_inputs_visible_to_the_closure(closure_workspace, monkeypatch, native_name):
    """验证封装应用扩展时保留原生资源供依赖闭包解析。"""
    root = closure_workspace
    site = root / "site-packages"
    app = root.parent / "app"
    source = app / "src"
    native = _elf(source / "drivers" / native_name)
    (source / "main.py").write_text("VALUE = 1\n", encoding="utf-8")
    # A similar filename with ordinary data must still be packed as data.
    (source / "settings.so.1").write_text("plain text settings\n", encoding="utf-8")
    from builder.fs import copy_tree_contents
    copy_tree_contents(source, site)
    (site / "main.py").unlink()
    compiled = _elf(site / "builder_bundles" / "builder_main.so")
    monkeypatch.setattr(egg, "app_dir", lambda: app)

    files = egg.application_files(site, {compiled.relative_to(site).as_posix()})

    assert files == ["builder_bundles/builder_main.so", "settings.so.1"]
    config = egg.EggConfig()
    archive = egg.pack_egg(site, root / "bundle" / egg.EGG_NAME, files, config)
    egg.remove_packed_files(site, files)
    # The archive carries a manifest of per-member digests in addition to the
    # application files themselves.
    from builder.egg_loader import MANIFEST_NAME
    assert set(egg.read_egg_members(archive, config.key_hex)) == set(files) | {MANIFEST_NAME}
    assert (site / native.relative_to(source)).is_file()
    assert not compiled.exists()
    monkeypatch.setattr(bundle, "dependency_names", lambda path, env: ["libmissing.so.1"])
    with pytest.raises(RuntimeError, match="libmissing.so.1"):
        bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])


def test_existing_origin_dependency_is_normalized_without_copying(tmp_path, monkeypatch):
    """PBS 包内库无需复制也应规范化 DT_NEEDED，保持真实库目标与相对搜索路径。"""
    from builder.native import bundle
    from builder.native.deps import Dependency

    owner = tmp_path / "libpython3.so"
    library = tmp_path / "libpython3.13.so.1.0"
    commands = []
    monkeypatch.setattr(bundle.shutil, "which", lambda _: "patchelf")
    monkeypatch.setattr(bundle, "elf_dynamic_entries", lambda _: [])
    monkeypatch.setattr(bundle.subprocess, "run", lambda cmd, **kw: commands.append(cmd))
    bundle._relocate_linux_dependencies(
        [Dependency(owner, "$ORIGIN/../lib/libpython3.13.so.1.0", library, False)], set()
    )
    assert commands == [
        ["patchelf", "--replace-needed", "$ORIGIN/../lib/libpython3.13.so.1.0", library.name, str(owner)],
        ["patchelf", "--set-rpath", "$ORIGIN", str(owner)],
    ]
