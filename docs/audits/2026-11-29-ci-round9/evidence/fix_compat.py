from pathlib import Path
p=Path('.github/workflows/validate.yml');s=p.read_text().replace('      legacy_host: ${{ steps.scope.outputs.legacy_host }}\n','').replace(", legacy_host=available[(3, 8)]",'')
needle='      - uses: actions/setup-python@v6\n        with:\n          python-version: ${{ matrix.runtime-python && needs.scope.outputs.legacy_host || needs.scope.outputs.host }}'
s=s.replace(needle,'''      # Cython的目标C ABI能力由其Requires-Python决定；旧目标翻译器单独安装，宿主仍用最新版本。
      - uses: actions/setup-python@v6
        if: matrix.runtime-python
        id: cython-python
        with:
          python-version: ${{ matrix.runtime-python }}
      - name: Install target-compatible Cython translator
        if: matrix.runtime-python
        run: python -m pip install --upgrade Cython
      - uses: actions/setup-python@v6
        with:
          python-version: ${{ needs.scope.outputs.host }}''')
s=s.replace("          BUILDER_CI_TARGET: ${{ matrix.target }}", "          BUILDER_CYTHON_PYTHON: ${{ steps.cython-python.outputs.python-path }}\n          BUILDER_CI_TARGET: ${{ matrix.target }}")
s=s.replace('pip setuptools pytest wheel Cython PyYAML','pip setuptools pytest wheel Cython PyYAML importlib-metadata')
p.write_text(s)
p=Path('tools/builder/application_build.py');s=p.read_text();needle='    env = _cython_env(host_python)\n';s=s.replace(needle,'    if os.environ.get("BUILDER_CYTHON_PYTHON"):\n        host_python = Path(os.environ["BUILDER_CYTHON_PYTHON"])\n'+needle,1);p.write_text(s)
p=Path('tools/builder/package.py');s=p.read_text().replace('shlex.join(frontend)', '" ".join(shlex.quote(arg) for arg in frontend)').replace('shlex.join([tc.compiler, "rc"])','" ".join(shlex.quote(arg) for arg in [tc.compiler, "rc"])');p.write_text(s)
p=Path('tools/builder/release.py');s=p.read_text().replace("        return _publish(work, release, DIST / 'releases' / target.key)","        # TemporaryDirectory持有work的清理职责；发布器仅清理独立的组装子目录。\n        return _publish(payload, release, DIST / 'releases' / target.key)");p.write_text(s)
p=Path('tests/tools/test_trim.py');s=p.read_text().replace('    from importlib import metadata','    try:\n        from importlib import metadata\n    except ImportError:\n        import importlib_metadata as metadata');p.write_text(s)
p=Path('launcher/src/PyUpper.cpp');s=p.read_text().replace('#include <Python.h>','#include <Python.h>\n// CPython旧Windows头文件重命名snprintf；现代C++标准库不提供std::_snprintf。\n#ifdef snprintf\n#undef snprintf\n#endif')
s=s.replace('using PreConfigInit =','#if PY_VERSION_HEX >= 0x03080000\nusing PreConfigInit =').replace('using ConfigClear = void (*)(PyConfig*);','using ConfigClear = void (*)(PyConfig*);\n#endif')
s=s.replace('bool failed(PyStatus s) {','#if PY_VERSION_HEX >= 0x03080000\nbool failed(PyStatus s) {').replace('\nstruct RuntimeLoad {','\n#endif\n\nstruct RuntimeLoad {',1)
s=s.replace('int PyUpper::run(const std::vector<std::string>& argv) {','''int PyUpper::run(const std::vector<std::string>& argv) {
#if PY_VERSION_HEX < 0x03080000
    // PEP587未在旧SDK提供：工具宿主可以更旧，但目标初始化不能伪造隔离语义。
    report_fatal("Target SDK lacks PEP 587 isolated initialization APIs");
    return 5;
#else''')
# This is the last function in the translation unit.
end=s.rfind('\n}');s=s[:end]+'\n#endif'+s[end:];p.write_text(s)
