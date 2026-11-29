import json,hashlib,urllib.request,zipfile,concurrent.futures,re
from pathlib import Path
p=Path('.tmp/ci-audit/round9/head-run');m=json.loads((p/'py-upper-release-manifest/release-manifest.json').read_text());arts=json.loads((p/'artifacts.json').read_text())['artifacts']
expected={'linux-arm64','linux-x86_64','macos-arm64','macos-x86_64','windows-arm64','windows-x86','windows-x86_64'}
assert {x['target'] for x in m['targets']}==expected and len(m['targets'])==7

def verify(t):
 a=next(x for x in arts if x['name']=='py-upper-'+t['target']);f=p/(a['name']+'.zip');url=f"https://nightly.link/upper-endcomputer/py_upper/actions/artifacts/{a['id']}.zip"
 if not f.exists():
  with urllib.request.urlopen(url,timeout=120) as r,f.open('wb') as out:
   while chunk:=r.read(1024*1024):out.write(chunk)
 with f.open('rb') as s:actual='sha256:'+hashlib.file_digest(s,'sha256').hexdigest()
 assert actual==a['digest'],(a['name'],'archive digest')
 with zipfile.ZipFile(f) as z:
  names={i.filename for i in z.infolist() if not i.is_dir()};entries=t['files'];assert len({e['path'] for e in entries})==len(entries)
  prefix='dist/' if all('dist/'+e['path'] in names for e in entries) else ''
  if t['target']=='linux-arm64':
   missing={prefix+e['path'] for e in entries}-names
   assert len(missing)==2 and all(n.endswith(('.tar.gz','.deb')) for n in missing)
   for kind in ('tgz','deb'):
    ra=next(x for x in arts if x['name']=='release-'+kind+'-linux-arm64')
    rf=p/(ra['name']+'.zip')
    with urllib.request.urlopen(f"https://nightly.link/upper-endcomputer/py_upper/actions/artifacts/{ra['id']}.zip",timeout=120) as rr:rf.write_bytes(rr.read())
    assert 'sha256:'+hashlib.sha256(rf.read_bytes()).hexdigest()==ra['digest']
    with zipfile.ZipFile(rf) as rz:
     assert len(rz.namelist())==1
     rn=rz.namelist()[0];release_entry=next(e for e in entries if e['path']=='releases/linux-arm64/'+rn)
     data=rz.read(rn);assert len(data)==release_entry['size'] and hashlib.sha256(data).hexdigest()==release_entry['sha256']
   entries=[e for e in entries if prefix+e['path'] in names]
  assert names=={prefix+e['path'] for e in entries},t['target']
  for e in entries:
   assert re.fullmatch('[0-9a-f]{64}',e['sha256'])
   info=z.getinfo(prefix+e['path']);assert info.file_size==e['size']
   with z.open(info) as s:assert hashlib.file_digest(s,'sha256').hexdigest()==e['sha256'],e['path']
 result={'target':t['target'],'files':len(entries),'archive_bytes':f.stat().st_size,'archive_sha256':actual,'all_hashes_match':True};print(json.dumps(result),flush=True);return result
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(verify,m['targets']))
(p/'hash-verification.json').write_text(json.dumps(results,indent=2));print('ALL 7 TARGETS VERIFIED',sum(r['files'] for r in results),flush=True)
