from pathlib import Path
p=Path('.github/workflows/validate.yml');s=p.read_text()
s=s.replace("env:\n  # 官方稳定清单核实后更新此唯一版本；矩阵与所有宿主共用。\n  PYTHON_STABLE: &python-stable '3.15.2'\n\n",'')
s=s.replace('      full: ${{ steps.scope.outputs.full }}','      full: ${{ steps.scope.outputs.full }}\n      versions: ${{ steps.scope.outputs.versions }}\n      host: ${{ steps.scope.outputs.host }}\n      runtime: ${{ steps.scope.outputs.runtime }}')
a=s.index('          import json\n');b=s.index('\n  build-tool-compat:',a)
s=s[:a]+'''          import json
          import os
          import re
          import urllib.request
          from pip._vendor.packaging.version import Version
          from pip._vendor.packaging.specifiers import SpecifierSet

          with urllib.request.urlopen('https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json') as response:
              manifest = json.load(response)
          available = {}
          for item in manifest:
              version = Version(item['version'])
              if any(f['platform'] == 'linux' and f['arch'] == 'x64' and f.get('platform_version') == '22.04' for f in item['files']):
                  minor = version.release[:2]
                  if minor not in available or version > Version(available[minor]):
                      available[minor] = item['version']
          versions = [available[k] for k in sorted(available)]
          assert versions, 'official runner installation manifest is empty'
          with urllib.request.urlopen('https://pypi.org/pypi/PySide6/json') as response:
              qt = json.load(response)
          compatible = SpecifierSet(qt['info']['requires_python'])
          runtime = next(v for v in reversed(versions) if compatible.contains(Version(v), prereleases=True))
          values = dict(full='true', versions=json.dumps(versions), host=versions[-1], runtime=runtime)
          with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
              for key, value in values.items():
                  output.write(key + '=' + value + '\\n')
          print(json.dumps(dict(values, qt=qt['info']['version'], requires_python=str(compatible)), indent=2))
''' +s[b:]
s=s.replace('  build-tool-compat:\n','  build-tool-compat:\n    needs: scope\n')
s=s.replace("python-version: ['3.7', '3.8', '3.9', '3.10', '3.11', '3.12', '3.13', '3.14', *python-stable, '3.16.0-alpha.2']",'python-version: ${{ fromJSON(needs.scope.outputs.versions) }}')
s=s.replace("        if: matrix.python-version == env.PYTHON_STABLE\n",'')
s=s.replace('python-version: ${{ env.PYTHON_STABLE }}','python-version: ${{ matrix.runtime-python || needs.scope.outputs.host }}',1)
s=s.replace('BUILDER_CI_RUNTIME_PYTHON: ${{ matrix.runtime-python || env.PYTHON_STABLE }}','BUILDER_CI_RUNTIME_PYTHON: ${{ matrix.runtime-python || needs.scope.outputs.runtime }}')
s=s.replace('    needs: native-integration\n','    needs: [scope, native-integration]\n')
s=s.replace('python-version: ${{ env.PYTHON_STABLE }}','python-version: ${{ needs.scope.outputs.host }}')
s=s.replace('      # 三个 Windows x64 宿主共享全量验证；差异配置仍执行专项与真实目标冒烟。','      # 每个平台与目标配置都执行完整测试；专项继续保留。')
s=s.replace("        if: matrix.os != 'windows-2025' || (matrix.target == 'windows-x86_64' && !matrix.runtime-python)\n",'')
s=s.replace('python-version: ${{ matrix.runtime-python || needs.scope.outputs.host }}\n','python-version: ${{ matrix.runtime-python || needs.scope.outputs.host }}\n          allow-prereleases: true\n')
s=s.replace('python-version: ${{ needs.scope.outputs.host }}\n','python-version: ${{ needs.scope.outputs.host }}\n          allow-prereleases: true\n')
s=s.replace('# The default target follows the stable host. The Windows 3.8','# The default target follows the latest Qt-compatible interpreter. Windows 3.8')
s=s.replace('# Qt6 GUI采用PySide6/shiboken6 6.12.0，macOS最低14；不声明macOS13支持。','# Qt6 GUI依赖由PyPI解析，版本与平台边界由上游元数据决定。')
p.write_text(s)
p=Path('tests/tools/test_build_tool_compat.py');s=p.read_text().replace('BUILDER_CI_RUNTIME_PYTHON: ${{ matrix.runtime-python || env.PYTHON_STABLE }}','BUILDER_CI_RUNTIME_PYTHON: ${{ matrix.runtime-python || needs.scope.outputs.runtime }}');p.write_text(s)
# Python3.7 lacks Path.unlink(missing_ok); preserve only FileNotFound suppression.
p=Path('tools/builder/fs.py');s=p.read_text();s+='''\n\ndef unlink_missing(path: Path) -> None:
    """删除可选文件，只忽略不存在错误，兼容旧解释器的 pathlib。"""
    try:
        path.unlink()
    except FileNotFoundError:
        pass
''';p.write_text(s)
for name in ('egg','qt_prune','pbs','net','application_build'):
 p=Path('tools/builder')/(name+'.py');s=p.read_text();s=s.replace('from __future__ import annotations','from __future__ import annotations\n\nfrom .fs import unlink_missing',1)
 import re
 s=re.sub(r'(\(site / relative\)|\b(?:target|path|raw|partial|setup))\.unlink\(missing_ok=True\)',r'unlink_missing(\1)',s)
 p.write_text(s)
p=Path('tools/builder/wheels.py');s=p.read_text().replace('dist_info.name.removesuffix(".dist-info")','dist_info.name[:-len(".dist-info")]');p.write_text(s)
p=Path('tools/builder/application_build.py');s=p.read_text().replace('判断版本是否属于当前构建器已支持的 Cython 主次版本范围。','判断 Cython 版本字符串是否可识别；不设置版本区间。');s=s.replace("import importlib.metadata as m; d=next(m.distributions(name='Cython'), None); print(d.version if d else '')","import Cython; print(Cython.__version__)");p.write_text(s)
