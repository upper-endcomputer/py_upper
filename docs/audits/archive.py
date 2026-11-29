from pathlib import Path
import os,json,hashlib,shutil,subprocess,datetime,re
R=Path.cwd(); T=R/'.tmp'; A=R/'docs/audits'; W=T/'archive-20261129-4161'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def measure(p): return {'du_bytes':int(subprocess.check_output(['du','-s','-B1',str(p)]).split()[0]),'du_human':subprocess.check_output(['du','-sh',str(p)],text=True).strip(),'regular_files':sum(len([f for f in fs if not (Path(d)/f).is_symlink()]) for d,ds,fs in os.walk(p,followlinks=False))}
before=json.loads((W/'before.json').read_text())
reports={'optimization':['optimization-audit/REPORT.md','optimization-audit/EXECUTION-REPORT.md'],'compat':['optimization-audit/COMPATIBILITY-REPORT.md'],'ci-round9':['ci-audit/REPORT-round9.md'],'cleanup':['cleanup/REPORT.md']}
attachments=['inventory.md','inventory-classified.md','classified-subset.md','policies.md']
selected={}
for theme,paths in reports.items():
 for p in paths:selected[T/p]=(theme,Path(p).name,'report')
for p in (T/'optimization-audit').iterdir():
 if p.is_file() and p not in selected and p.name!='.coverage':selected[p]=('optimization','evidence/'+p.name,'evidence')
for sub in ['coverage-before','coverage-after','coverage-entrypoints','startup-success']:
 for p in (T/'optimization-audit'/sub).iterdir():
  if p.is_file() and not p.name.startswith('.'):selected[p]=('optimization',f'evidence/{sub}/{p.name}','evidence')
c=T/'optimization-audit/compat'
for p in c.iterdir():
 if p.is_file(): selected[p]=('compat','evidence/'+p.name,'evidence')
 elif p.name.startswith('3.'):
  for f in p.iterdir():
   if f.is_file():selected[f]=('compat',f'evidence/{p.name}/{f.name}','evidence')
c=T/'ci-audit/round9'
for p in c.iterdir():
 if p.is_file() and p.name not in ['filesystem-files.txt','symlinks-not-followed.txt']:
  selected[p]=('ci-round9',('' if p.name in attachments else 'evidence/')+p.name,'attachment' if p.name in attachments else 'evidence')
for sub in ['head-run','baseline-public','run','run2','run3','run4','final-run','verified','acceptance']:
 for p in (c/sub).rglob('*'):
  if p.is_file() and not p.is_symlink() and p.suffix not in ['.zip','.pyc']:
   selected[p]=('ci-round9',f'evidence/{sub}/'+str(p.relative_to(c/sub)),'evidence')
for p in (T/'cleanup').iterdir():
 if p.is_file() and p not in selected:selected[p]=('cleanup','evidence/'+p.name,'evidence')
manifest=[]
for src,(theme,rel,kind) in sorted(selected.items()):
 dst=A/('2026-11-29-'+theme)/rel;dst.parent.mkdir(parents=True,exist_ok=True)
 assert not dst.exists() or sha(dst)==sha(src),dst
 shutil.copy2(src,dst);h=sha(src);assert sha(dst)==h
 st=src.stat();manifest.append(dict(source=str(src.relative_to(R)),destination=str(dst.relative_to(R)),kind=kind,bytes=st.st_size,mtime_utc=datetime.datetime.fromtimestamp(st.st_mtime,datetime.timezone.utc).isoformat(),sha256=h))
dump(A/'manifest.json',manifest)
# Record each existing entry before deletion, without following links.
entries=[]
by_source={x['source']:x for x in manifest}
for d,ds,fs in os.walk(T,followlinks=False):
 for n in ds+fs:
  p=Path(d)/n; rel=p.relative_to(T)
  if rel.parts[0] in ['review','archive-20261129-4161'] or str(rel)=='build.lock':continue
  st=p.lstat();m=by_source.get(str(p.relative_to(R)))
  reason='已逐字节归档，SHA256一致' if m else '可再生工具/环境/缓存/测试副本或安装与解包产物；结论数据已独立归档'
  if rel.parts[0]=='ci-audit' and len(rel.parts)>2 and rel.parts[2] in ['run','run2','run3','run4','final-run']:reason='被 head-run 最终验收取代；历史小型取证已归档，压缩产物可再生' if not m else reason
  if p.name in ['filesystem-files.txt','symlinks-not-followed.txt']:reason='可再生路径枚举；扫描脚本、统计、逐行内容命中与分类清单已归档'
  entries.append(dict(path=str(p.relative_to(R)),type='symlink' if p.is_symlink() else 'directory' if p.is_dir() else 'file',bytes=st.st_size,mtime_ns=st.st_mtime_ns,reason=reason,archive=m['destination'] if m else None,link=os.readlink(p) if p.is_symlink() else None))
dump(W/'deletion-plan.json',entries)
# Compact durable decision ledger; all files separately classified in compressed JSONL.
import gzip
with gzip.open(A/'deletion-inventory.jsonl.gz','wt',encoding='utf-8') as out:
 for e in entries:out.write(json.dumps(e,ensure_ascii=False)+'\n')
inv=['# 原件盘点（UTC）','','| 类型 | 原路径 | 字节 | 修改时间 | 归档路径 |','|---|---|---:|---|---|']
for m in manifest:
 if m['kind'] in ['report','attachment']:inv.append(f"| {m['kind']} | `{m['source']}` | {m['bytes']} | {m['mtime_utc']} | [{Path(m['destination']).name}]({m['destination'].removeprefix('docs/audits/')}) |")
(A/'INVENTORY.md').write_text('\n'.join(inv)+'\n')
for theme in reports:
 items=[x for x in manifest if '/2026-11-29-'+theme+'/' in x['destination']]
 lines=['# '+theme+'：报告与证据导航','','报告正文按原始字节保存，原有绝对路径、命令与历史结论不改写。原路径迁移映射如下；浏览归档时请用本页相对链接。脚本保留原命令供取证，复跑前需重建工具环境并调整输出到新的 `.tmp/<任务>-<唯一编号>/`，不要在归档目录运行写入操作。','','| 原路径 | 归档文件 |','|---|---|']
 for m in items:lines.append(f"| `{m['source']}` | [{Path(m['destination']).relative_to('docs/audits/2026-11-29-'+theme)}]({Path(m['destination']).relative_to('docs/audits/2026-11-29-'+theme)}) |")
 (A/('2026-11-29-'+theme)/'README.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({'before':before,'archived_files':len(manifest),'archived_bytes':sum(m['bytes'] for m in manifest),'reports':sum(m['kind']=='report' for m in manifest),'attachments':sum(m['kind']=='attachment' for m in manifest)},ensure_ascii=False,indent=2))
