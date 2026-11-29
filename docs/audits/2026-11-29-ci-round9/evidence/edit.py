from pathlib import Path
p=Path('.github/workflows/validate.yml');s=p.read_text().replace('    branches: [develop]\n','').replace("    tags: ['v*']\n",'')
a=s.index('# 同一分支/PR');b=s.index('# 验证只需',a);s=s[:a]+'# 不设置项目并发group；使用平台账户并发额度，不串行替换旧运行。\n'+s[b:]
a=s.index('          event = json.loads');b=s.index("          with open(os.environ['GITHUB_OUTPUT']",a);s=s[:a]+'          full = True\n'+s[b:]
s=s.replace("*python-stable]","*python-stable, '3.16.0-alpha.2']").replace("          python-version: ${{ matrix.python-version }}","          python-version: ${{ matrix.python-version }}\n          allow-prereleases: true")
s=s.replace("'pip<25.1' 'setuptools' 'pytest<8' wheel 'Cython>=3.1,<3.3'",'pip setuptools pytest wheel Cython PyYAML').replace("'Cython>=3.1,<3.3' pytest",'Cython pytest PyYAML')
for x in ['PySide6==6.12.0','pyserial==3.5','bleak==3.0.2','qasync==0.28.0','PySide2==5.15.2.1']:s=s.replace(x,x.split('==')[0])
# Full history for each checkout; no shallow depth implicitly imposed by checkout.
s=s.replace('          persist-credentials: false\n','          persist-credentials: false\n          fetch-depth: 0\n').replace('          fetch-depth: 0\n          fetch-depth: 0\n','          fetch-depth: 0\n')
p.write_text(s)
p=Path('tools/requirements.txt');p.write_text(p.read_text().replace('tomli>=2.0,<3;','tomli;'))
for name in ['app/pyproject.toml.example','app/pyproject.toml']:
 p=Path(name);s=p.read_text();s=s.replace('    "setuptools>=71,<72; python_version < \'3.9\'",\n    "setuptools>=77; python_version >= \'3.9\'",','    "setuptools",').replace('Cython>=3.1,<3.3','Cython');p.write_text(s)
p=Path('tools/builder/application_build.py');s=p.read_text().replace('CYTHON_REQUIREMENT = "Cython>=3.1,<3.3"','CYTHON_REQUIREMENT = "Cython"');s=s.replace('return (major, minor) in {(3, 1), (3, 2)}','return major >= 0 and minor >= 0');p.write_text(s)
p=Path('tools/check_comments.py');s=p.read_text().replace("['git', 'ls-files', '-z']","['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z']");p.write_text(s)
p=Path('tests/tools/test_build_tool_compat.py');s=p.read_text();a=s.index('def test_ci_triggers_are_scoped_to_develop():');b=s.index('\n\ndef test_ci_builds_the_oldest',a)
s=s[:a]+'''def test_ci_triggers_are_unfiltered():
    """精确验证所有push/PR不设分支和tag过滤，完整验证仍有手动与定时入口。"""
    import yaml
    data = yaml.safe_load(VALIDATION_WORKFLOW.read_text(encoding="utf-8"))
    triggers = data.get("on", data.get(True))
    assert triggers == {"push": None, "pull_request": None,
                        "workflow_dispatch": None, "schedule": [{"cron": "23 2 * * *"}]}

'''+s[b:]
s=s.replace('assert not _supported_cython("3.0.12")','assert _supported_cython("3.0.12")\n    assert _supported_cython("3.3.2")\n    assert _supported_cython("99.0.0a1")\n    assert not _supported_cython(None)\n    assert not _supported_cython("invalid")\n    from builder.application_build import CYTHON_REQUIREMENT\n    assert CYTHON_REQUIREMENT == "Cython"')
s=s.replace('dependencies: \'[\\"PySide2==5.15.2.1\\"]\'','dependencies: \'[\\"PySide2\\"]\'')
s=s.replace('@pytest.mark.parametrize("installed_version", ["3.2.4", "3.0.12"])','@pytest.mark.parametrize("installed_version", ["3.3.2", None])').replace('return installed_version if commands else "3.0.12"','return installed_version if commands else None').replace('if installed_version == "3.0.12":','if installed_version is None:')
p.write_text(s)
