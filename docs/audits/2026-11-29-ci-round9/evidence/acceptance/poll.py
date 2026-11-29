import json,time,urllib.request
from pathlib import Path
p=Path('.tmp/ci-audit/round9/acceptance');base='https://api.github.com/repos/upper-endcomputer/py_upper/actions/runs/46237077394'
for i in range(35):
 try:
  for name,url in [('run',base),('jobs',base+'/jobs?per_page=100')]:
   with urllib.request.urlopen(url,timeout=30) as f:d=json.load(f)
   (p/(name+'.json')).write_text(json.dumps(d,indent=2))
  r=json.loads((p/'run.json').read_text());jobs=d['jobs'];print(r['status'],r['conclusion'],[(j['name'],j['conclusion'] or j['status']) for j in jobs],flush=True)
  if r['status']=='completed':break
 except Exception as e:print(type(e).__name__,str(e),flush=True)
 time.sleep(45)
