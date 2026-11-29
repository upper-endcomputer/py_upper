from pathlib import Path
import json,os,hashlib,shutil,subprocess
R=Path.cwd();T=R/'.tmp';W=T/'archive-20261129-4161';A=R/'docs/audits'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((A/'manifest.json').read_text());entries=json.loads((W/'deletion-plan.json').read_text())
for x in m:assert sha(R/x['source'])==x['sha256']==sha(R/x['destination']),x
for e in entries:
 p=R/e['path'];st=p.lstat();assert st.st_size==e['bytes'] and st.st_mtime_ns==e['mtime_ns'],p
# No files created since the inventory may be silently discarded.
expected={e['path'] for e in entries};actual=set()
for d,ds,fs in os.walk(T,followlinks=False):
 for n in ds+fs:
  p=Path(d)/n;rel=p.relative_to(T)
  if rel.parts[0] not in ['review','archive-20261129-4161'] and str(rel)!='build.lock':actual.add(str(p.relative_to(R)))
assert actual==expected,(actual-expected,expected-actual)
lock=T/'build.lock';lock_state=(lock.stat().st_ino,sha(lock),lock.stat().st_mtime_ns)
review=[(str(p.relative_to(T)),p.lstat().st_ino,p.lstat().st_mtime_ns) for p in [T/'review',*(T/'review').rglob('*')]]
removed=[]
for p in sorted(T.iterdir()):
 if p.name in ['review','build.lock','archive-20261129-4161']:continue
 size=int(subprocess.check_output(['du','-s','-B1',str(p)]).split()[0]);removed.append({'path':str(p.relative_to(R)),'allocated_bytes':size})
 if p.is_symlink() or p.is_file():p.unlink()
 else:shutil.rmtree(p)
assert (lock.stat().st_ino,sha(lock),lock.stat().st_mtime_ns)==lock_state
assert [(str(p.relative_to(T)),p.lstat().st_ino,p.lstat().st_mtime_ns) for p in [T/'review',*(T/'review').rglob('*')]]==review
(A/'cleanup-result.json').write_text(json.dumps({'deleted_top_level':removed,'deleted_entries':len(entries),'source_hash_checks':len(m),'build_lock_unchanged':True,'review_unchanged':True},ensure_ascii=False,indent=2)+'\n')
print('deleted entries',len(entries),'lock and review unchanged')
