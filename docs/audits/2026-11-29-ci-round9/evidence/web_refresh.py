import urllib.request,re,html,json,sys
from pathlib import Path
p=Path(sys.argv[1]);p.mkdir(exist_ok=True);run=sys.argv[2];base='https://github.com/upper-endcomputer/py_upper/actions/runs/'+run
headers={'X-Requested-With':'XMLHttpRequest','Accept':'text/html'}
def fetch(u):
 with urllib.request.urlopen(urllib.request.Request(u,headers=(headers if '/graph/' in u else {})),timeout=30) as r:return r.read().decode()
def plain(s):return html.unescape(re.sub('<[^>]+>',' ',s)).strip()
s=fetch(base);(p/'run.html').write_text(s);allhtml=[s]
for i,u in enumerate(re.findall(r'data-update-url="([^"]+)"',s)):
 if '/graph/matrix/' in u:
  m=fetch('https://github.com'+html.unescape(u));(p/('matrix'+str(i)+'.html')).write_text(m);allhtml.append(m)
jobs=[]
for doc in allhtml:
 for a in re.findall(r'<a class="WorkflowJob-title.*?</a>',doc,re.S):
  url=re.search(r'href="([^"]+)"',a);name=re.search(r'data-target="streaming-graph-job.name">(.*?)</span>',a,re.S);state=re.search(r'aria-label="([^"]+)"',a);dur=re.search(r'class="flex-self-baseline[^>]*>(.*?)</div>',a,re.S)
  if not url or not name:continue
  status=html.unescape(state[1]).strip(': ') if state else 'unknown';duration=plain(dur[1]) if dur else '';seconds=sum(int(n)*{'h':3600,'m':60,'s':1}[unit] for n,unit in re.findall(r'(\d+)([hms])',duration)) if duration else None
  jobs.append({'id':int(url[1].rsplit('/',1)[1]),'name':plain(name[1]),'conclusion':'success' if status=='completed successfully' else status,'duration':duration,'seconds':seconds,'url':'https://github.com'+url[1]})
arts=[]
for row in re.findall(r'<tr role="row" data-artifact-id=.*?</tr>',s,re.S):
 aid=re.search(r'data-artifact-id="(\d+)"',row);name=re.search(r'<span class="text-bold color-fg-default"[^>]*>(.*?)</span>',row,re.S);digest=re.search(r'sha256:[a-f0-9]{64}',row)
 assert aid and name and digest
 arts.append({'id':int(aid[1]),'name':plain(name[1]),'digest':digest[0]})
status=re.search(r'>Status</span>\s*<span[^>]*>(.*?)</span>',s,re.S)
result={'id':int(run),'status':plain(status[1]) if status else 'unknown','jobs':jobs,'artifacts':arts,'source':'GitHub public HTML, REST rate-limited'}
(p/'web-evidence.json').write_text(json.dumps(result,indent=2));(p/'artifacts.json').write_text(json.dumps({'artifacts':arts},indent=2))
print(result['status'],[(j['name'],j['conclusion'],j['duration']) for j in jobs], 'artifacts',len(arts))
