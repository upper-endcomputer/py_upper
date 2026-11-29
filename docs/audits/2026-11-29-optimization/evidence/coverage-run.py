import pathlib,os,subprocess,sys,json
r=pathlib.Path.cwd();a=r/'.tmp/optimization-audit';label=sys.argv[1];d=a/('coverage-'+label);d.mkdir(exist_ok=True)
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(a/'audit-deps'),COVERAGE_RCFILE=str(r/'.coveragerc'),COVERAGE_FILE=str(d/'.coverage'),TMPDIR=str(a/'tmp'),XDG_CACHE_HOME=str(a/'cache'),QT_QPA_PLATFORM='offscreen')
py=str(r/'.tmp/ci-audit/venv/bin/python');records=[]
commands=[['run','-m','pytest','-q','-rs','-p','no:cacheprovider','--basetemp='+str(d/'tmp'),'--durations=15','--junitxml='+str(d/'junit.xml')],['combine'],['json','-o',str(d/'coverage.json')]]
if label == 'before': commands[0] += ['-k', 'not test_input_lock_toolchain']
for i,cmd in enumerate(commands):
 with (d/(str(i)+'.log')).open('w') as f:p=subprocess.run([py,'-m','coverage']+cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
 records.append({'command':[py,'-m','coverage']+cmd,'rc':p.returncode});print(records[-1],flush=True)
(d/'commands.json').write_text(json.dumps(records,indent=2))
