import pathlib,subprocess,os,json,time
r=pathlib.Path.cwd();a=r/'.tmp/optimization-audit';s=a/'snapshot';py=r/'.tmp/ci-audit/venv/bin/python'
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(a/'audit-deps'),TMPDIR=str(a/'tmp'),XDG_CACHE_HOME=str(a/'cache'),COVERAGE_FILE=str(a/'.coverage'),QT_QPA_PLATFORM='offscreen',AI_UPPER_HOME=str(a/'app-home'),BUILDER_HEADLESS='1',BUILDER_NO_DIALOG='1')
commands=[('pytest',[str(py),'-m','coverage','run','--branch','--source=app/src,tools','-m','pytest','-q','-rs','-p','no:cacheprovider','--basetemp='+str(a/'pytest-tmp'),'--durations=10','--junitxml='+str(a/'junit.xml')]),('coverage',[str(py),'-m','coverage','json','-o',str(a/'coverage.json')]),('ruff',[str(a/'audit-deps/bin/ruff'),'check','--no-cache','--output-format=json','app/src','tools','tests','conftest.py']),('comments',[str(py),'tools/check_comments.py'])]
results=[]
for name,cmd in commands:
 with (a/(name+'.log')).open('w') as f:
  t=time.perf_counter();p=subprocess.run(cmd,cwd=s,env=env,stdout=f,stderr=subprocess.STDOUT);results.append(dict(name=name,command=cmd,cwd=str(s),rc=p.returncode,seconds=time.perf_counter()-t));print(results[-1],flush=True)
 (a/'checks.json').write_text(json.dumps(results,indent=2))
