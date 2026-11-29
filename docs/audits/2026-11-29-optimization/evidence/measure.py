import subprocess,os,pathlib,time,json,statistics,hashlib
r=pathlib.Path.cwd(); a=r/'.tmp/optimization-audit'; binary=r/'dist/Upper/Upper'
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(a/'tmp'),XDG_CACHE_HOME=str(a/'cache'),BUILDER_EGG_CACHE=str(a/'egg-cache'),QT_QPA_PLATFORM='offscreen',BUILDER_HEADLESS='1',BUILDER_NO_DIALOG='1',AI_UPPER_HOME=str(a/'app-home'))
rows=[]
for i in range(6):
 t=time.perf_counter()
 try:
  p=subprocess.run([str(binary)],cwd=a,env=env,capture_output=True,text=True,timeout=30); row={'run':i,'seconds':time.perf_counter()-t,'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
 except subprocess.TimeoutExpired:row={'run':i,'seconds':time.perf_counter()-t,'timeout':True}
 rows.append(row)
 if row.get('rc')!=0:break
(a/'startup.json').write_text(json.dumps({'command':[str(binary)],'env_overrides':{k:env[k] for k in ['TMPDIR','XDG_CACHE_HOME','BUILDER_EGG_CACHE','QT_QPA_PLATFORM','BUILDER_HEADLESS','BUILDER_NO_DIALOG','PYTHONDONTWRITEBYTECODE']},'sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'runs':rows},indent=2));print(json.dumps(rows,indent=2))
