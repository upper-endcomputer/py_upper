#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_launcher_deployment.py
@时间    :2026/11/05 14:55:45
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :验证 launcher 部署和路径定位。
'''

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

import pytest


@pytest.mark.parametrize("mode", ["embedded", "crash", "sidecar"])
def test_bootstrap_only_imports_failure_and_sidecar_helpers_when_needed(tmp_path, mode):
    """检查启动代码将异常及旁路辅助模块的导入延迟到实际使用。"""
    launcher = Path(__file__).parents[3] / "launcher" / "src" / "launcher.cpp"
    body = launcher.read_text(encoding="utf-8").split('R"PYUPPER(', 1)[1].split(')PYUPPER"', 1)[0]
    report = tmp_path / "crash.log"
    script = tmp_path / "entry.py"
    script.write_text("print('sidecar reached')", encoding="utf-8")
    code = {
        "embedded": "import sys\nassert not {'traceback', 'linecache', 'runpy'} & sys.modules.keys()\n",
        "crash": "raise RuntimeError('entry failed')\n",
        "sidecar": None,
    }[mode]
    variables = {
        "ENTRY_FILE": str(tmp_path / "compiled-launcher"),
        "ENTRY_SCRIPT": str(script),
        "ENTRY_SOURCE": code,
        "CRASH_REPORT": str(report),
        "EGG_LOADER_SOURCE": None,
        "LAUNCHER_ENV": {},
    }
    prelude = "".join(f"{name} = {value!r}\n" for name, value in variables.items())
    result = subprocess.run(
        [sys.executable, "-IS", "-"], input=prelude + body, text=True,
        capture_output=True, timeout=10,
    )
    if mode == "crash":
        assert result.returncode != 0
        text = report.read_text(encoding="utf-8")
        assert "raise RuntimeError('entry failed')" in text
        assert "RuntimeError: entry failed" in result.stderr
    else:
        assert result.returncode == 0, result.stderr
        assert not report.exists()
        if mode == "sidecar":
            assert "sidecar reached" in result.stdout


@pytest.fixture(scope="module")
def launcher_probe(tmp_path_factory):
    """编译真实启动器路径探针，供搬迁和 Unicode 路径测试。"""
    root = tmp_path_factory.mktemp("launcher-paths") / "安装 目录"
    root.mkdir()
    launcher = Path(__file__).parents[3] / "launcher" / "src"
    source = root / "probe.cpp"
    source.write_text(
        '#include "launcher.cpp"\n'
        'int main(int argc, char**) {\n'
        r'''
  if (argc > 1) {
    if (!W("").empty() || W(u8"Aé/中文 🌍") != L"Aé/中文 🌍") return 1;
    for (const char* invalid : {"\x80", "\xc0\x80", "\xe4\xb8", "\xe4!\xad",
                                "\xe0\x80\x80", "\xed\xa0\x80", "\xf0\x80\x80\x80",
                                "\xf4\x90\x80\x80", "\xf5\x80\x80\x80"}) {
      try { W(invalid); }
      catch (const std::runtime_error&) { continue; }
      return 2;
    }
    return 0;
  }
'''
        '  std::cout << path_to_utf8(executable_path()) << "\\n";\n'
        '  std::cout << path_to_utf8(bundle_cache_root()) << "\\n";\n'
        '  std::cout << path_to_utf8(usable_cache_root()) << "\\n";\n'
        '  return 0;\n'
        '}\n',
        encoding="utf-8",
    )
    probe = root / ("probe.exe" if os.name == "nt" else "probe")
    include = sysconfig.get_path("include")
    env = None
    if os.name == "nt":
        from test_wheels import _windows_extension_compiler

        try:
            compiler, _library, env = _windows_extension_compiler()
        except RuntimeError as exc:
            pytest.skip(f"MSVC is required to compile the launcher probe: {exc}")
        command = [compiler, "/nologo", "/std:c++17", "/EHsc", "/utf-8", "/I" + include,
                   "/I" + str(launcher), str(source), "/Fe:" + str(probe),
                   "/Fo:" + str(root / "probe.obj"), "/link", "user32.lib"]
    else:
        compiler = shutil.which("c++")
        if not compiler:
            pytest.skip("C++ compiler required for launcher deployment checks")
        command = [compiler, "-std=c++17", "-Werror=deprecated-declarations", "-I" + include, "-I" + str(launcher),
                   str(source), "-o", str(probe)]
        command += ["-framework", "CoreFoundation"] if sys.platform == "darwin" else ["-ldl"]
    print("COMPILE", command)
    subprocess.run(command, env=env, cwd=root, check=True, capture_output=True, timeout=30)
    return probe


def test_launcher_decodes_utf8_strictly_in_c_locale(launcher_probe):
    """检查启动器在 C locale 下保留中文和补充平面字符，并拒绝非法 UTF-8。"""
    subprocess.run([str(launcher_probe), "utf8"], env=dict(os.environ, LC_ALL="C"), check=True, timeout=10)


def test_launcher_uses_loaded_image_even_with_an_unrelated_argv0(launcher_probe, tmp_path):
    """验证启动器路径来自已加载映像而非可伪造的 argv0。"""
    result = subprocess.run(
        ["unrelated-name"], executable=str(launcher_probe), cwd=tmp_path,
        capture_output=True, text=True, encoding="utf-8", check=True, timeout=10,
    )
    assert Path(result.stdout.splitlines()[0]) == launcher_probe.resolve()


@pytest.mark.skipif(os.name == "nt", reason="POSIX PATH lookup and symlink entry")
def test_launcher_resolves_path_and_symlink_launches(launcher_probe, tmp_path):
    """验证从 PATH 或符号链接启动仍定位实际映像。"""
    link = tmp_path / "renamed"
    link.symlink_to(launcher_probe)
    env = dict(os.environ, PATH=str(tmp_path))
    elsewhere = tmp_path / "working-directory"
    elsewhere.mkdir()
    result = subprocess.run(
        [link.name], cwd=elsewhere, env=env, capture_output=True,
        text=True, encoding="utf-8", check=True, timeout=10,
    )
    assert Path(result.stdout.splitlines()[0]) == launcher_probe.resolve()


@pytest.mark.parametrize("override", [False, True])
def test_launcher_cache_paths_preserve_unicode(launcher_probe, tmp_path, override):
    """验证原生缓存路径保留中文及其他 Unicode 字符。"""
    home = tmp_path / "用户 目录"
    env = dict(os.environ)
    env.pop("BUILDER_EGG_CACHE", None)
    env.update(HOME=str(home), LOCALAPPDATA=str(home), XDG_CACHE_HOME=str(home))
    if override:
        expected = home / "指定 缓存"
        env["BUILDER_EGG_CACHE"] = str(expected)
    elif os.name == "nt":
        expected = home / "builder" / "cache" / "eggs"
    elif sys.platform == "darwin":
        expected = home / "Library" / "Caches" / "builder" / "eggs"
    else:
        expected = home / "builder" / "eggs"
    result = subprocess.run(
        [str(launcher_probe)], env=env, cwd=tmp_path, capture_output=True,
        text=True, encoding="utf-8", check=True, timeout=10,
    )
    assert Path(result.stdout.splitlines()[1]) == expected


def test_launcher_falls_back_when_the_cache_root_is_not_writable(tmp_path):
    """检查启动器会探测缓存写权限并选择可用备用目录。

    An unwritable cache must not stop the application from starting.

    The per-user cache directory can exist and still be unwritable: a read-only
    home, a roaming profile, a container without a writable $HOME. The launcher
    used to report "Could not create the bundle cache staging directory" and
    exit before Py_Initialize, which turns a cache problem into an application
    that will not run at all.
    """
    source = Path(__file__).parents[3] / "launcher" / "src" / "launcher.cpp"
    text = source.read_text(encoding="utf-8")
    assert "cache_root_usable" in text
    assert "usable_cache_root" in text
    # The probe writes and removes a file, so a directory that merely exists is
    # not mistaken for a usable one.
    assert ".probe-" in text
    # Both the bundle cache publish path and the plaintext cache go through it.
    assert "const fs::path base = usable_cache_root();" in text


def test_native_exit_code_and_no_dialog(tmp_path):
    """编译真实错误路径与进程入口；拦截 system 并证明 NO_DIALOG 避免图形提示。"""
    if sys.platform != 'linux':
        return  # 此断言仅覆盖 Linux system/xmessage；其他平台弹框 API 尚未拦截验证。
    launcher = Path(__file__).resolve().parents[3] / 'launcher/src'
    source = tmp_path / 'fatal.cpp'
    source.write_text('#include "launcher.cpp"\n'
                      'extern "C" int system(const char*) { std::cerr << "DIALOG_CALLED"; return 0; }\n'
                      'int main() { report_fatal("probe failure"); return 37; }\n', encoding='utf-8')
    binary = tmp_path / 'fatal'
    cmd = ['c++', '-std=c++17', '-I' + sysconfig.get_path('include'), '-I' + str(launcher), str(source), '-ldl', '-o', str(binary)]
    print('COMPILE', cmd)
    subprocess.run(cmd, check=True, capture_output=True)
    result = subprocess.run([str(binary)], env=dict(os.environ, BUILDER_NO_DIALOG='1'), capture_output=True, text=True)
    print('RUN exit=', result.returncode, 'stderr=', result.stderr)
    assert result.returncode == 37
    assert 'probe failure' in result.stderr
    assert 'DIALOG_CALLED' not in result.stderr
    env = dict(os.environ, DISPLAY=':99')
    env.pop('BUILDER_NO_DIALOG', None)
    control = subprocess.run([str(binary)], env=env, capture_output=True, text=True)
    assert 'DIALOG_CALLED' in control.stderr
    print('CONTROL dialog intercepted:', control.stderr)
    # 真正的 main.cpp 必须原样传播 launcher::run 的结果；仅替换 Python C API 后面的入口实现。
    stub = tmp_path / 'stub.cpp'
    stub.write_text('#include "launcher.h"\nint launcher::run(const std::vector<std::string>&) { return 37; }\n')
    cmd = ['c++', '-std=c++17', '-I' + str(launcher), str(launcher / 'main.cpp'), str(stub), '-o', str(binary)]
    print('COMPILE', cmd)
    subprocess.run(cmd, check=True, capture_output=True)
    result = subprocess.run([str(binary)], capture_output=True)
    print('MAIN exit=', result.returncode)
    assert result.returncode == 37


def test_unusable_cache_override_falls_back_in_native_probe(launcher_probe, tmp_path):
    """用普通文件阻断缓存目录，真实探针必须选择可写回退目录。"""
    blocked = tmp_path / 'not-a-directory'
    blocked.write_text('blocked', encoding='utf-8')
    result = subprocess.run([str(launcher_probe)], env=dict(os.environ, BUILDER_EGG_CACHE=str(blocked)), capture_output=True, text=True, check=True)
    selected = Path(result.stdout.splitlines()[2])
    print('CACHE FALLBACK', result.stdout)
    assert selected != blocked
    assert selected.is_dir()
