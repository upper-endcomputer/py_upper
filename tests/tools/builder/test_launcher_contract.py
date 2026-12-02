#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_launcher_contract.py
@时间    :2026/11/29 08:57:07
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :无需编译器的 launcher 配置与生成源码契约。
'''

from pathlib import Path
import re


def test_cmake_and_generator_contract(tmp_path):
    """解析 CMake 调用与真实生成输出，覆盖 Windows 构建定义及嵌入启动协议。"""
    from builder import package, config
    root = Path(__file__).resolve().parents[3]
    cmake = '\n'.join(line.split('#', 1)[0] for line in (root / 'launcher/CMakeLists.txt').read_text(encoding="utf-8").splitlines())
    compact = ''.join(cmake.split())
    for call in ['set_target_properties(PyUpperPROPERTIESWIN32_EXECUTABLETRUE)',
                 'target_sources(PyUpperPRIVATE"${BUILDER_EMBEDDED_SOURCE}")',
                 'target_link_options(PyUpperPRIVATE"-Wl,--subsystem,windows")',
                 'target_compile_definitions(PyUpperPRIVATEHAVE_SNPRINTF)',
                 'target_compile_definitions(PyUpperPRIVATEBUILDER_CONSOLE)',
                 'set_property(TARGETPyUpperPROPERTYMSVC_RUNTIME_LIBRARY"MultiThreaded$<$<CONFIG:Debug>:Debug>")']:
        assert call in compact
    assert re.search(r'option\(BUILDER_LAUNCHER_CONSOLE\s+"[^"]+"\s+OFF\)', cmake)
    for definition in ('BUILDER_APP_NAME', 'BUILDER_HAS_EMBEDDED_SOURCE', 'BUILDER_CACHE_NAMESPACE'):
        assert re.search(r'target_compile_definitions\(PyUpper PRIVATE '+definition, cmake)
    source = (root / 'tools/builder/package.py').read_text(encoding="utf-8")
    for flag in ('-DBUILDER_APP_NAME=', '-DBUILDER_EMBEDDED_SOURCE=', '-DBUILDER_CACHE_NAMESPACE=', '-DBUILDER_LAUNCHER_CONSOLE=ON'):
        assert flag in source
    generated = package.write_embedded_source(tmp_path, config.TARGETS['linux-arm64']).read_text(encoding="utf-8")
    assert config.entry_source() in generated
    assert package.smoke_source(config.TARGETS['linux-arm64']) in generated
    assert 'kEntry' in generated and 'kSmoke' in generated
