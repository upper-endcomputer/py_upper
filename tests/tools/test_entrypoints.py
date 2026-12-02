#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_entrypoints.py
@时间    :2026/11/29 22:03:22
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :隔离主入口和 CI/桌面探针；只模拟外部运行，不执行构建或打开窗口。
'''

import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_main_exit_code(monkeypatch):
    monkeypatch.setitem(sys.modules,'application',SimpleNamespace(main=lambda:23))
    with pytest.raises(SystemExit) as caught:runpy.run_path(str(ROOT/'app/src/main.py'),run_name='__main__')
    assert caught.value.code==23


@pytest.mark.parametrize('key',['linux-arm64','windows-x86_64'])
def test_ci_gui_probe(monkeypatch,tmp_path,key):
    from tools import ci_gui_dependencies as mod
    monkeypatch.chdir(tmp_path)
    script=tmp_path/'probe.py';script.write_text('# probe')
    monkeypatch.setattr(mod, "build_dir", lambda: tmp_path)
    monkeypatch.setattr(mod,'write_smoke_script',lambda *a:script)
    monkeypatch.setattr(mod,'runtime_python',lambda t:Path('python'))
    monkeypatch.setattr(mod,'target_runtime_dir',lambda t:tmp_path)
    monkeypatch.setattr(mod,'runtime_spec',lambda t:SimpleNamespace(provider='pbs'))
    monkeypatch.setattr(mod,'sdk_info',lambda t:{'python_executable':'sdk-python'})
    monkeypatch.setattr(sys,'argv',['probe',key])
    calls=[]
    monkeypatch.setattr(mod.subprocess,'run',lambda *a,**k:calls.append((a,k)) or SimpleNamespace(stdout='ok',returncode=7))
    assert mod.main()==7
    assert 'qasync' in script.read_text()
    assert ('PYTHONHOME' in calls[0][1]['env']) == (key!='windows-x86_64')


def test_ci_release_missing_artifact(monkeypatch,tmp_path):
    from tools import ci_release as mod
    monkeypatch.setattr(mod, "build_dir", lambda: tmp_path)
    monkeypatch.setattr(mod,'__file__',str(tmp_path/'tools/ci_release.py'))
    monkeypatch.setattr(sys,'argv',['probe','linux-arm64'])
    with pytest.raises(AssertionError):mod.main()


@pytest.mark.parametrize('exposed',[True,False])
def test_desktop_probe(monkeypatch,tmp_path,exposed):
    from tools import desktop_probe as mod
    callbacks=[]
    class Timer:
        def __init__(self):self.timeout=SimpleNamespace(connect=callbacks.append)
        def start(self,*a):pass
        def stop(self):pass
    window=SimpleNamespace(windowHandle=lambda:SimpleNamespace(isExposed=lambda:exposed),grab=lambda:SimpleNamespace(save=lambda p:True))
    class App:
        def __init__(self,args):
            self.qt_app=SimpleNamespace(platformName=lambda:'xcb')
            self.mvvm_app=SimpleNamespace(get_view=lambda n:SimpleNamespace(_window=window))
        def run(self):callbacks[0]()
        def quit(self):pass
    monkeypatch.setitem(sys.modules,'application',SimpleNamespace(PyUpperApplication=App))
    monkeypatch.setitem(sys.modules,'utils.qt_compat',SimpleNamespace(QtCore=SimpleNamespace(QTimer=Timer)))
    monkeypatch.setattr(sys,'argv',['probe','--platform','xcb','--output',str(tmp_path),'--timeout','-1'])
    assert mod.main()==(0 if exposed else 1)
    result=json.loads((tmp_path/'result.json').read_text())
    assert ('error' in result) != exposed


def test_ci_release_hashes_and_smoke(monkeypatch,tmp_path,capsys):
    """模拟解包器和 launcher，核对两格式摘要与 CI 输出，不构建安装包。"""
    import hashlib
    from tools import ci_release as mod
    monkeypatch.setattr(mod, "build_dir", lambda: tmp_path/'build')
    monkeypatch.setattr(mod,'__file__',str(tmp_path/'tools/ci_release.py'))
    monkeypatch.setattr(mod,'app_name',lambda:'Upper')
    monkeypatch.setattr(sys,'argv',['probe','linux-arm64'])
    release=tmp_path/'dist/releases/linux-arm64';release.mkdir(parents=True)
    for name in ('upper.tar.gz','upper.deb'):(release/name).write_bytes(b'package-content')
    def unpack(destination):
        launcher=Path(destination)/'opt/upper/Upper';launcher.parent.mkdir(parents=True);launcher.touch()
    class Archive:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def extractall(self,destination,**kwargs):
            assert kwargs['filter']=='data'
            unpack(destination)
    monkeypatch.setattr(mod.tarfile,'open',lambda *a:Archive())
    def run(command,**kwargs):
        if command[0]=='dpkg-deb':unpack(command[-1])
        else:
            assert kwargs['env']['BUILDER_HEADLESS']=='1'
            assert 'PYTHONPATH' not in kwargs['env']
        return SimpleNamespace(stdout='GUI OK offscreen',returncode=0)
    monkeypatch.setattr(mod.subprocess,'run',run)
    # CI entry uses the latest host; emulate file_digest on old test interpreters.
    monkeypatch.setattr(mod.hashlib,'file_digest',lambda stream,algorithm:hashlib.sha256(stream.read()),raising=False)
    output=tmp_path/'outputs';monkeypatch.setenv('GITHUB_OUTPUT',str(output))
    assert mod.main()==0
    logs=capsys.readouterr().out
    assert logs.count(hashlib.sha256(b'package-content').hexdigest())==4
    assert 'tgz=' in output.read_text() and 'deb=' in output.read_text()
