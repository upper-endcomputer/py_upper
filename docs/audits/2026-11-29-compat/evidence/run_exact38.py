import pathlib,subprocess,os,json,time
r=pathlib.Path.cwd();a=r/'.tmp/optimization-audit/compat';uv=a/'uv-tool/bin/uv'
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(r/'.tmp/optimization-audit/tmp'),UV_CACHE_DIR=str(a/'cache'),PIP_CACHE_DIR=str(a/'cache'),XDG_CACHE_HOME=str(a/'cache'),QT_QPA_PLATFORM='offscreen')
records=[]
for minor in ['3.8.18']:
 d=a/minor;d.mkdir(exist_ok=True);py=a/'pythons/cpython-3.8.18-linux-aarch64-gnu/bin/python3.8';vp=d/'venv/bin/python'
 cmds=[('venv',[str(uv),'venv','--python',str(py),str(d/'venv')]),('install',[str(uv),'pip','install','--python',str(vp),'pytest','setuptools','wheel','Cython','PyYAML','importlib-metadata']),('version',[str(vp),'-VV']),('pytest',[str(vp),'-m','pytest','-q','-rs','-p','no:cacheprovider','--basetemp='+str(d/'tmp'),'--junitxml='+str(d/'junit.xml')]),('app',[str(vp),'tools/check_app_tests.py']),('comments',[str(vp),'tools/check_comments.py'])]
 for name,cmd in cmds:
  start=time.perf_counter()
  with (d/(name+'.log')).open('w') as f:p=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
  v=dict(minor=minor,step=name,rc=p.returncode,seconds=time.perf_counter()-start,command=cmd);records.append(v);print(v,flush=True);(a/'exact38-results.json').write_text(json.dumps(records,indent=2))
  if p.returncode and name in ['venv','install']:break
