import json,urllib.request,zipfile,hashlib,concurrent.futures,xml.etree.ElementTree as ET,sys
from pathlib import Path
p=Path(sys.argv[1]);run=sys.argv[2]
if (p/'artifacts.json').exists():d=json.loads((p/'artifacts.json').read_text())
else:
 with urllib.request.urlopen('https://api.github.com/repos/upper-endcomputer/py_upper/actions/runs/'+run+'/artifacts?per_page=100',timeout=30) as r:d=json.load(r)
 (p/'artifacts.json').write_text(json.dumps(d,indent=2))
def fetch(a):
 f=p/(a['name']+'.zip')
 if f.exists():data=f.read_bytes()
 else:
  with urllib.request.urlopen('https://nightly.link/upper-endcomputer/py_upper/actions/artifacts/'+str(a['id'])+'.zip',timeout=120) as r:data=r.read()
 assert 'sha256:'+hashlib.sha256(data).hexdigest()==a['digest'];f.write_bytes(data)
 with zipfile.ZipFile(f) as z:z.extractall(p/a['name'])
 if a['name'].startswith(('python-tests-', 'native-tests-')):
  report=p/a['name']/('unit-results.xml' if a['name'].startswith('native-tests-') else 'python-results.xml')
  if not report.exists(): return {'name':a['name'],'no_junit':True}
  root=ET.parse(report);cases=list(root.iter('testcase'));fail=sum(c.find('failure') is not None or c.find('error') is not None for c in cases);skip=sum(c.find('skipped') is not None for c in cases)
  app=(p/a['name']/'app-tests.log').read_text().strip()[-1000:] if (p/a['name']/'app-tests.log').exists() else 'see job step success'
  out={'version':a['name'],'total':len(cases),'passed':len(cases)-fail-skip,'failed':fail,'skipped':skip,'app':app};print(out,flush=True);return out
 return {'manifest':a['name']}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(fetch,[a for a in d['artifacts'] if a['name'].startswith(('python-tests-', 'native-tests-')) or a['name']=='py-upper-release-manifest']))
(p/'counts.json').write_text(json.dumps(results,indent=2))
