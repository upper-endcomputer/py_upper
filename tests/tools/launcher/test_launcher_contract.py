"""无需编译器的 launcher 配置与生成源码契约。"""
from pathlib import Path
import re


def test_cmake_and_generator_contract(tmp_path):
    """解析 CMake 调用与真实生成输出，覆盖 Windows 构建定义及嵌入启动协议。"""
    from appbuild import package, config
    root = Path(__file__).resolve().parents[3]
    cmake = '\n'.join(line.split('#', 1)[0] for line in (root / 'launcher/CMakeLists.txt').read_text().splitlines())
    compact = ''.join(cmake.split())
    for call in ['set_target_properties(PyUpperPROPERTIESWIN32_EXECUTABLETRUE)',
                 'target_sources(PyUpperPRIVATE"${APPBUILD_EMBEDDED_SOURCE}")',
                 'target_link_options(PyUpperPRIVATE"-Wl,--subsystem,windows")',
                 'target_compile_definitions(PyUpperPRIVATEHAVE_SNPRINTF)',
                 'target_compile_definitions(PyUpperPRIVATEAPPBUILD_CONSOLE)',
                 'set_property(TARGETPyUpperPROPERTYMSVC_RUNTIME_LIBRARY"MultiThreaded$<$<CONFIG:Debug>:Debug>")']:
        assert call in compact
    assert re.search(r'option\(APPBUILD_LAUNCHER_CONSOLE\s+"[^"]+"\s+OFF\)', cmake)
    for definition in ('APPBUILD_APP_NAME', 'APPBUILD_HAS_EMBEDDED_SOURCE', 'APPBUILD_CACHE_NAMESPACE'):
        assert re.search(r'target_compile_definitions\(PyUpper PRIVATE '+definition, cmake)
    source = (root / 'tools/appbuild/package.py').read_text()
    for flag in ('-DAPPBUILD_APP_NAME=', '-DAPPBUILD_EMBEDDED_SOURCE=', '-DAPPBUILD_CACHE_NAMESPACE=', '-DAPPBUILD_LAUNCHER_CONSOLE=ON'):
        assert flag in source
    generated = package.write_embedded_source(tmp_path, config.TARGETS['linux-arm64']).read_text()
    assert config.entry_source() in generated
    assert package.smoke_source(config.TARGETS['linux-arm64']) in generated
    assert 'kEntry' in generated and 'kSmoke' in generated
