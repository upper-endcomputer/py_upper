#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :inspect.py
@时间    :2026/09/30 14:12:55
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :按文件头识别原生格式与架构。不能只凭扩展名判断动态库。
'''

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BinaryInfo:
    path: Path
    format: str
    arch: str
    # PE only: IMAGE_OPTIONAL_HEADER.Subsystem.  None for every other format and
    # for truncated images where the optional header is not fully readable.
    subsystem: int | None = None
    # Relocatable object files can have a native image header without being
    # loadable by the target process.  Discovery keeps this bit separate from
    # the format and architecture so callers can still inspect their headers.
    loadable: bool = True


PE_MACHINE = {0x8664: "x86_64", 0xAA64: "arm64", 0x14C: "x86"}

PE_SUBSYSTEM_GUI = 2
PE_SUBSYSTEM_CONSOLE = 3
PE_SUBSYSTEM = {PE_SUBSYSTEM_GUI: "gui", PE_SUBSYSTEM_CONSOLE: "console"}
MACH_CPU = {0x01000007: "x86_64", 0x0100000C: "arm64", 7: "x86"}

# ARM64EC images declare IMAGE_FILE_MACHINE_AMD64 (0x8664) so that x64 code can
# link against them, which makes the machine field alone indistinguishable from
# a real x64 image.  The .hexpthk section holding the ARM64EC hybrid export
# thunks is what tells them apart; a plain x64 image never carries one.  Windows
# on Arm64 loads ARM64EC images in Arm64 and x64 processes alike, and the CPython
# runtime ships one (vcruntime140_1.dll), so an arm64 target has to accept them.
_ARM64EC_MACHINE = 0x8664
_ARM64EC_SECTION = b".hexpthk"

# Image arch -> target arches that can load it under a different name.  ARM64EC
# binaries are not usable on x64-only hardware, so windows-x86_64 still rejects
# them.
_COMPATIBLE_TARGETS = {"arm64ec": frozenset({"arm64"})}

# Mach-O magic values are byte-order dependent.  The previous implementation
# treated FEEDFACF as little-endian, which reversed 0x0100000c (arm64) into
# 0x0c000001 and caused valid Apple Silicon dylibs to be rejected.
_MACH_LITTLE_MAGICS = {0xCFFAEDFE, 0xCEFAEDFE}
_MACH_BIG_MAGICS = {0xFEEDFACF, 0xFEEDFACE}
_FAT_BIG_MAGIC = 0xCAFEBABE
_FAT_LITTLE_MAGIC = 0xBEBAFECA
_FAT64_BIG_MAGIC = 0xCAFEBABF
_FAT64_LITTLE_MAGIC = 0xBFBAFECA

# Executable, fixed VM library, preload, dylib, dynamic linker and bundle.
# MH_OBJECT / MH_DSYM and LLVM bitcode are compiler/debug inputs, not images
# the application can load (including universal Python config/python.o).
_MACH_LOADABLE_FILETYPES = frozenset({2, 3, 5, 6, 7, 8, 11})
# ET_EXEC and ET_DYN; exclude relocatable objects and core dumps.
_ELF_LOADABLE_TYPES = frozenset({2, 3})


def _pe_has_arm64ec_section(data: bytes, pe: int) -> bool:
    """在 PE 完整节表中识别 ARM64EC 元数据节，避免误判为普通 x64。

    Whether the PE carries the ARM64EC metadata section.

    The section table follows the optional header and can sit past the first
    bytes read for the machine field, so it is looked up in the whole image.
    """
    if pe + 24 > len(data):
        return False
    section_count = struct.unpack_from("<H", data, pe + 6)[0]
    optional_size = struct.unpack_from("<H", data, pe + 20)[0]
    table = pe + 24 + optional_size
    entries = data[table:table + section_count * 40]
    return any(entries[offset:offset + 8].startswith(_ARM64EC_SECTION) for offset in range(0, len(entries) - 7, 40))


def _pe_subsystem(data: bytes, pe: int) -> int | None:
    """读取 PE32/PE32+ 公共偏移处的子系统字段；截断时返回 None。

    Return the PE optional header's Subsystem field.

    PE32 and PE32+ disagree about the layout of the fields before Subsystem
    (PE32+ drops BaseOfData), but the byte offset from the start of the optional
    header is 68 in both cases, so one offset serves either optional header.
    """
    offset = pe + 24 + 68
    if offset + 2 > len(data):
        return None
    return struct.unpack_from("<H", data, offset)[0] or None


def _mach_arches(data: bytes, magic: int) -> set[str]:
    """依据 Mach-O 字节序解析 CPU 类型集合。"""
    little = magic in _MACH_LITTLE_MAGICS
    endian = "<" if little else ">"
    cputype = struct.unpack_from(endian + "I", data, 4)[0]
    return {MACH_CPU.get(cputype, f"0x{cputype:08x}")}


def _mach_loadable(data: bytes, magic: int) -> bool:
    """区分可加载 Mach-O 与目标文件或调试文件；头部截断报错。"""
    if len(data) < 16:
        raise ValueError("Truncated Mach-O header")
    endian = "<" if magic in _MACH_LITTLE_MAGICS else ">"
    file_type = struct.unpack_from(endian + "I", data, 12)[0]
    return file_type in _MACH_LOADABLE_FILETYPES


def _fat_entries(data: bytes, magic: int) -> list[tuple[int, int, int]]:
    """解析 universal 32/64 位架构表，返回 CPU、偏移及长度并检查表边界。"""
    little = magic in {_FAT_LITTLE_MAGIC, _FAT64_LITTLE_MAGIC}
    endian = "<" if little else ">"
    if len(data) < 8:
        raise ValueError("Truncated Mach-O universal header")
    nfat_arch = struct.unpack_from(endian + "I", data, 4)[0]
    is_64 = magic in {_FAT64_BIG_MAGIC, _FAT64_LITTLE_MAGIC}
    entry_size = 32 if is_64 else 20
    if not nfat_arch or len(data) < 8 + nfat_arch * entry_size:
        raise ValueError(f"Truncated Mach-O universal header: {len(data)} bytes")
    entries = []
    for index in range(nfat_arch):
        offset = 8 + index * entry_size
        cputype = struct.unpack_from(endian + "I", data, offset)[0]
        start, size = struct.unpack_from(endian + ("QQ" if is_64 else "II"), data, offset + 8)
        entries.append((cputype, start, size))
    return entries


def _fat_arches(data: bytes, magic: int) -> set[str]:
    """从 universal 架构条目提取可识别的架构名称集合。"""
    return {MACH_CPU.get(cpu, f"0x{cpu:08x}") for cpu, _, _ in _fat_entries(data, magic)}


def _fat_loadable(path: Path, data: bytes, magic: int) -> bool:
    """逐切片检查文件边界和可加载类型；任一无效切片使镜像不可加载。"""
    entries = _fat_entries(data, magic)
    file_size = path.stat().st_size
    loadable = []
    with path.open("rb") as stream:
        for _, start, size in entries:
            if start < 8 or size < 4 or start + size > file_size:
                raise ValueError(f"Invalid Mach-O slice bounds: {path}")
            stream.seek(start)
            header = stream.read(min(size, 16))
            slice_magic = struct.unpack_from(">I", header)[0]
            loadable.append(
                slice_magic in _MACH_LITTLE_MAGICS | _MACH_BIG_MAGICS
                and _mach_loadable(header, slice_magic)
            )
    return all(loadable)


def inspect(path: Path) -> BinaryInfo:
    # Discovery also sees archives and data without native suffixes. Read only
    # the header unless a PE section table extends beyond it; inspecting a
    # Python ZIP must not load the entire runtime into memory.
    """按二进制头识别 PE、ELF 或 Mach-O；通常仅读头部，必要时补读 PE 节表。"""
    with path.open("rb") as stream:
        data = stream.read(4096)
    raw = data
    if data[:2] == b"MZ" and len(data) >= 0x40:
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        if pe + 6 <= len(data) and data[pe:pe + 4] == b"PE\0\0":
            machine = struct.unpack_from("<H", data, pe + 4)[0]
            arch = PE_MACHINE.get(machine, f"0x{machine:04x}")
            if pe + 24 <= len(data):
                sections = struct.unpack_from("<H", data, pe + 6)[0]
                optional_size = struct.unpack_from("<H", data, pe + 20)[0]
                end = pe + 24 + optional_size + sections * 40
                if end > len(data):
                    with path.open("rb") as stream:
                        raw = stream.read(end)
            if machine == _ARM64EC_MACHINE and _pe_has_arm64ec_section(raw, pe):
                arch = "arm64ec"
            return BinaryInfo(path, "PE", arch, _pe_subsystem(raw, pe))
    if len(data) >= 4:
        magic = struct.unpack_from(">I", data, 0)[0]
        if magic in _MACH_LITTLE_MAGICS | _MACH_BIG_MAGICS:
            loadable = _mach_loadable(data, magic)
            return BinaryInfo(
                path,
                "Mach-O",
                next(iter(_mach_arches(data, magic))),
                loadable=loadable,
            )
        if magic in {_FAT_BIG_MAGIC, _FAT_LITTLE_MAGIC, _FAT64_BIG_MAGIC, _FAT64_LITTLE_MAGIC}:
            return BinaryInfo(path, "Mach-O universal", "universal", loadable=_fat_loadable(path, data, magic))
    if len(data) >= 20 and data[:4] == b"\x7fELF":
        # e_ident[5] selects the ELF byte order. e_machine is at offset 18.
        if data[5] == 1:
            endian = "<"
        elif data[5] == 2:
            endian = ">"
        else:
            raise ValueError(f"Invalid ELF byte order: {path}")
        elf_type = struct.unpack_from(endian + "H", data, 16)[0]
        machine = struct.unpack_from(endian + "H", data, 18)[0]
        elf = {62: "x86_64", 183: "arm64"}
        return BinaryInfo(
            path,
            "ELF",
            elf.get(machine, f"0x{machine:04x}"),
            loadable=elf_type in _ELF_LOADABLE_TYPES,
        )
    raise ValueError(f"Unsupported or invalid native binary: {path}")


_TARGET_FORMATS = {"windows": "PE", "macos": "Mach-O", "linux": "ELF"}


def target_format(target) -> str:
    """返回目标系统可加载的原生容器格式。

    Return the native container format the target OS can actually load."""
    try:
        return _TARGET_FORMATS[target.os]
    except KeyError as exc:
        raise RuntimeError(f"Unsupported target OS: {target.os}") from exc


def is_debug_artifact(path: Path) -> bool:
    """识别 dSYM 路径，排除仅用于调试的镜像。

    dSYM images are debugging data, not libraries the application loads."""
    return any(part.endswith(".dSYM") for part in path.parts)


def native_files(root: Path, target) -> list[Path]:
    """递归按文件头发现目标可加载镜像，包含无后缀辅助程序和版本化 ELF。

    Find target images by header, including versioned ELF and Qt helpers."""
    expected = target_format(target)
    result: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or is_debug_artifact(path):
            continue
        try:
            info = inspect(path)
        except (OSError, ValueError):
            continue
        # Runtime trees can carry foreign-format executable templates. They
        # are data on this platform and cannot enter its dependency graph.
        if info.loadable and info.format.startswith(expected):
            result.append(path)
    return sorted(set(result))


def expected_arch(target) -> str:
    """返回当前目标要求的架构名。"""
    return target.arch


# A wheel occasionally ships a native payload built for another architecture,
# which no image in that wheel loads (PySide2's win_amd64 wheels carry a 32-bit
# ucrtbase.dll). The guard is the right answer for that too, but the reader of
# the error has to be told which door leads out of it, or the tempting move is
# to weaken the guard instead.
_ARCH_MISMATCH_REMEDY = (
    " A foreign payload that no bundled image loads can be dropped with"
    " [tool.builder.native].exclude in the application pyproject.toml."
)


def compatible_with(arch: str, target_arch: str) -> bool:
    """判断镜像架构与目标是否一致，包含明确支持的 ARM64EC 规则。

    Whether a target of ``target_arch`` can load an image of ``arch``."""
    return arch == target_arch or target_arch in _COMPATIBLE_TARGETS.get(arch, ())


def verify_arch(path: Path, target) -> BinaryInfo:
    """校验单架构或 universal 镜像包含目标架构；不匹配时附带排除配置提示。"""
    info = inspect(path)
    if info.arch == "universal":
        data = path.read_bytes()[:4096]
        magic = struct.unpack_from(">I", data, 0)[0]
        arches = _fat_arches(data, magic)
        if expected_arch(target) not in arches:
            raise RuntimeError(
                f"Architecture mismatch: {path.name}: universal ({', '.join(sorted(arches))}), "
                f"expected {target.arch}." + _ARCH_MISMATCH_REMEDY
            )
        return info
    if not compatible_with(info.arch, expected_arch(target)):
        raise RuntimeError(
            f"Architecture mismatch: {path.name}: {info.arch}, expected {target.arch}."
            + _ARCH_MISMATCH_REMEDY
        )
    return info
