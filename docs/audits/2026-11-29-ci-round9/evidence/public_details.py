import json,re,html,urllib.request,concurrent.futures,datetime,sys
from pathlib import Path
p=Path(sys.argv[1]);web=json.loads((p/'web-evidence.json').read_text())
def parse(j):
 f=p/('job-'+str(j['id'])+'.html')
 if f.exists():s=f.read_text()
 else:
  with urllib.request.urlopen(j['url'],timeout=30) as r:s=r.read().decode()
  f.write_text(s)
 steps=[]
 for tag in re.findall(r'<check-step\s.*?>',s,re.S):
  d={k:html.unescape(v) for k,v in re.findall(r'data-([\w-]+)="([^"]*)"',tag)}
  steps.append({'name':d['name'],'number':int(d['number']),'conclusion':d['conclusion'],'started_at':d['started-at'],'completed_at':d['completed-at']})
 assert steps
 completed=max(x['completed_at'] for x in steps)
 dt=datetime.datetime.fromisoformat(completed.replace('Z','+00:00'))-datetime.timedelta(seconds=j['seconds'])
 return dict(j,steps=steps,completed_at=completed,started_at=dt.isoformat().replace('+00:00','Z'),status='completed',timing_source='public graph job duration + last check-step completed-at; REST unavailable')
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:jobs=list(pool.map(parse,[j for j in web['jobs'] if j['seconds'] is not None]))
(p/'jobs.json').write_text(json.dumps({'jobs':jobs},indent=2))
s=(p/'run.html').read_text();start=re.search(r'Triggered via push\s*<relative-time[^>]*datetime="([^"]+)"',s)
sha=re.search(r'/commit/([0-9a-f]{40})',s)
assert start and sha
r={'id':web['id'],'head_sha':sha[1],'status':'completed' if web['status']=='Success' else web['status'],'conclusion':'success' if web['status']=='Success' else web['status'],'run_started_at':start[1],'source':'public GitHub HTML; run start uses push trigger timestamp, not REST run_started_at'}
(p/'run.json').write_text(json.dumps(r,indent=2));print(len(jobs),sum(j['seconds'] for j in jobs),r)
