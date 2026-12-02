#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :test_toolchain_branches.py
@时间    :2026/11/29 22:03:22
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :用隔离工具路径覆盖平台决策，不下载或执行真实编译器。
'''

from types import SimpleNamespace
import pytest
from builder import toolchain as tc
from builder.config import TARGETS


@pytest.mark.parametrize('host,arch,key', [('Linux','x86_64','linux-x86_64'),('Linux','arm64','linux-arm64'),('Linux','arm64','linux-x86_64'),('Linux','x86_64','linux-arm64'),('Darwin','arm64','macos-arm64'),('Darwin','x86_64','macos-x86_64')])
@pytest.mark.parametrize('available',[True,False])
def test_unix_compiler_selection(monkeypatch,host,arch,key,available):
    monkeypatch.setattr(tc.platform,'system',lambda:host)
    monkeypatch.setattr(tc,'_host_arch',lambda:arch)
    monkeypatch.setattr(tc.shutil,'which',lambda name:'/tools/'+name if available else None)
    if not available:
        with pytest.raises(RuntimeError):tc.resolve_toolchain(TARGETS[key])
    else:
        result=tc.describe_toolchain(TARGETS[key])
        assert result['target']==key and result['compiler'].startswith('/tools/')


@pytest.mark.parametrize('key',['linux-arm64','macos-arm64'])
def test_wrong_host(monkeypatch,key):
    monkeypatch.setattr(tc.platform,'system',lambda:'Windows')
    with pytest.raises(RuntimeError):tc.resolve_toolchain(TARGETS[key])


@pytest.mark.parametrize('arch',['x86','x86_64','arm64'])
@pytest.mark.parametrize('target',['x86','x86_64','arm64'])
def test_msvc_pairs(monkeypatch,tmp_path,arch,target):
    monkeypatch.setattr(tc.platform,'system',lambda:'Windows')
    monkeypatch.setattr(tc,'_host_arch',lambda:arch)
    monkeypatch.setattr(tc,'_vs_install',lambda value:tmp_path)
    bat=tmp_path/'VC/Auxiliary/Build/vcvarsall.bat';bat.parent.mkdir(parents=True);bat.touch()
    seen=[]
    monkeypatch.setattr(tc,'_msvc_environment',lambda path,pair:seen.append(pair) or {'CC':'cl','CXX':'cl'})
    assert tc.resolve_toolchain(TARGETS['windows-'+target]).linker=='link.exe'
    assert seen==[tc.VCVARSALL_HOST_TARGET[arch,target]]


def test_msvc_missing_batch(monkeypatch,tmp_path):
    monkeypatch.setattr(tc.platform,'system',lambda:'Windows')
    monkeypatch.setattr(tc,'_vs_install',lambda value:tmp_path)
    with pytest.raises(RuntimeError,match='vcvarsall'):tc.resolve_toolchain(TARGETS['windows-x86'])


@pytest.mark.parametrize('output,ok',[('Path=C:\\bin\nVCToolsInstallDir=C:\\vc\nINCLUDE=C:\\include',True),('error setup failed',False)])
def test_msvc_environment(monkeypatch,tmp_path,output,ok):
    monkeypatch.setattr(tc.subprocess,'run',lambda *a,**k:SimpleNamespace(stdout=output,stderr='',returncode=1))
    if ok:assert tc._msvc_environment(tmp_path/'vc.bat','x86')['PATH']=='C:\\bin'
    else:
        with pytest.raises(RuntimeError,match='setup failed'):tc._msvc_environment(tmp_path/'vc.bat','x86')


@pytest.mark.parametrize('index',[{},[],{'master':{} }])
def test_bad_zig_index(monkeypatch,index):
    monkeypatch.setattr(tc,'http_json',lambda url:index)
    monkeypatch.setattr(tc,'ZIG_VERSION','master')
    with pytest.raises(RuntimeError):tc._zig_release('Linux','arm64')


def test_zig_network_error(monkeypatch):
    def fail(url):raise OSError('network unavailable')
    monkeypatch.setattr(tc,'http_json',fail)
    with pytest.raises(RuntimeError,match='network unavailable'):tc._zig_release('Linux','arm64')


def test_archive_and_missing_binary(tmp_path):
    import zipfile
    p=tmp_path/'bad.zip'
    with zipfile.ZipFile(p,'w') as z:z.writestr('../escape','bad')
    with pytest.raises(RuntimeError,match='Unsafe'):list(tc._safe_archive_members(p))
    with pytest.raises(RuntimeError,match='not found'):tc._find_zig(tmp_path)
