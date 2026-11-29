import json,hashlib,urllib.request,concurrent.futures,sys
from pathlib import Path
p=Path(sys.argv[1]);d=json.loads((p/'artifacts.json').read_text())
def fetch(a):
 f=p/(a['name']+'.zip')
 if not f.exists():
  with urllib.request.urlopen('https://nightly.link/upper-endcomputer/py_upper/actions/artifacts/'+str(a['id'])+'.zip',timeout=120) as r,f.open('wb') as out:
   while True:
    chunk=r.read(1024*1024)
    if not chunk:break
    out.write(chunk)
 with f.open('rb') as stream:digest='sha256:'+hashlib.file_digest(stream,'sha256').hexdigest()
 assert digest==a['digest'],a['name']
 a['size_in_bytes']=f.stat().st_size;print(a['name'],a['size_in_bytes'],flush=True);return a
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:d['artifacts']=list(pool.map(fetch,d['artifacts']))
d['size_source']='Actual downloaded ZIP byte count; SHA-256 equals digest in GitHub public run HTML'
(p/'artifacts.json').write_text(json.dumps(d,indent=2));print('TOTAL',sum(a['size_in_bytes'] for a in d['artifacts']),flush=True)
