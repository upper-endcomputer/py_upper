import os, stat, json, time, re, subprocess, shutil
from pathlib import Path
from datetime import datetime, timezone
R=Path('/home/agent/shared_workspace/pc/py_upper'); T=R/'.tmp'; C=T/'cleanup'
os.chdir(R)
assert Path.cwd().resolve()==R and subprocess.check_output(['git','rev-parse','--show-toplevel'],text=True).strip()==str(R)
assert not T.is_symlink()
I=json.loads((C/'inventory.json').read_text()); before=I['raw'][2]['output']
assert subprocess.check_output(['git','status','--porcelain'],text=True)==before
start=time.time(); cutoff=start-1800
tracked=set(subprocess.check_output(['git','ls-files','-z'],text=True).split('\0'))
def stamp(t): return datetime.fromtimestamp(t,timezone.utc).isoformat()
def rel(p): return str(p.relative_to(R))
def du(): return subprocess.check_output(['du','-s','-B1','.tmp'],text=True).strip()
pre=du(); nodes={}; keep={}; recent=[]; skipped=[]
audit=T/'ci-audit'
rounds=[p for p in audit.iterdir() if re.fullmatch(r'round\d+',p.name) and p.is_dir() and not p.is_symlink()]
latest=max(rounds,key=lambda p:(int(p.name[5:]),p.stat().st_mtime))
reports=[p for p in audit.glob('REPORT*.md') if p.is_file() and not p.is_symlink()]
report=max(reports,key=lambda p:p.stat().st_mtime)
keep[rel(latest)]='最新编号审计轮次，整棵目录保留'
keep[rel(report)]='按 mtime 最新总报告；最新轮次内没有 REPORT*.md'
keep[rel(C)]='本轮清理报告与核验凭据'
# 最新报告明确该环境仍用于 round9，保留共享测试依赖。
keep['.tmp/ci-audit/venv']='最新总报告第109行明确使用的测试环境，存疑在用未删'
keep['.tmp/ci-audit/actionlint']='最新轮次使用的共享校验工具，存疑在用未删'
print('LATEST',rel(latest),stamp(latest.stat().st_mtime),'REPORT',rel(report),stamp(report.stat().st_mtime),flush=True)
def scan(p):
 s=p.lstat(); k=rel(p); nodes[k]={'mtime':s.st_mtime,'atime':s.st_atime,'ino':s.st_ino,'mode':s.st_mode,'size':s.st_size,'blocks':s.st_blocks*512}
 if s.st_mtime>=cutoff: recent.append({'path':k,'mtime':stamp(s.st_mtime)})
 if k in keep: return
 if k in tracked or any(x.startswith(k+'/') for x in tracked):
  keep[k]='Git 跟踪路径或包含跟踪文件'; skipped.append({'path':k,'reason':keep[k]}); return
 if p.is_symlink():
  target=os.readlink(p); lexical=Path(os.path.abspath(p.parent/target))
  if not lexical.is_relative_to(T): reason='符号链接目标在根 .tmp 外，未读取目标'
  else:
   try:
    resolved=p.resolve(strict=True); reason='' if resolved.is_relative_to(T) else '符号链接最终目标在根 .tmp 外'
   except (OSError,RuntimeError): reason='悬空或无法确认目标的符号链接'
  if reason: keep[k]=reason; skipped.append({'path':k,'reason':reason,'target':target})
  return
 if stat.S_ISDIR(s.st_mode):
  if p.name=='wm' or (p.name=='usr' and (p/'lib').is_dir()):
   keep[k]='本机库/安装环境目录，可能包含测试垫片，存疑未删；atime仅为访问时间，无法证明最后使用时间'; skipped.append({'path':k,'reason':keep[k],'atime':stamp(s.st_atime)}); return
  if s.st_mtime>=cutoff and p not in (T,audit):
   keep[k]='最近30分钟修改的目录，连同子树保留'; return
  with os.scandir(p) as entries:
   for e in entries: scan(Path(e.path))
 elif not stat.S_ISREG(s.st_mode):
  keep[k]='特殊文件，存疑未删'; skipped.append({'path':k,'reason':keep[k]})
 if s.st_mtime>=cutoff and p not in (T,audit): keep[k]='最近30分钟修改'
scan(T)
# 保留目录内仍列出近期条目，仅读取元数据，不读取或改写文件。
for k in list(keep):
 p=R/k
 if not p.is_symlink() and p.is_dir() and p!=C:
  for base,dirs,files in os.walk(p,followlinks=False):
   for name in dirs+files:
    q=Path(base,name); s=q.lstat()
    if s.st_mtime>=cutoff: recent.append({'path':rel(q),'mtime':stamp(s.st_mtime)})
barriers=set(keep)
for k in list(keep):
 p=Path(k).parent
 while str(p)!='.': barriers.add(str(p)); p=p.parent
candidates=[]
for k in sorted(nodes,key=lambda x:(len(Path(x).parts),x)):
 if k in barriers: continue
 if not any(k==a or k.startswith(a+'/') for a in candidates): candidates.append(k)
state={'start_utc':stamp(start),'cutoff_utc':stamp(cutoff),'before_bytes':pre,'latest':rel(latest),'latest_mtime':stamp(latest.stat().st_mtime),'latest_report':rel(report),'keep':[{'path':k,'mtime':stamp((R/k).lstat().st_mtime),'reason':v} for k,v in keep.items()],'recent':recent,'skipped':skipped,'candidates':candidates,'deleted':[]}
(C/'state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2))
print('PLAN',len(candidates),'paths;',len(keep),'retained boundaries;',len(recent),'recent entries',flush=True)
if os.environ.get('CLEAN_EXECUTE')!='1': raise SystemExit(0)
for k in candidates:
 p=R/k
 if subprocess.check_output(['git','status','--porcelain'],text=True)!=before:
  state['halt']='Git 状态变化，已停止后续删除'; break
 # 每个待删根重新 realpath；全子树再次检查 mtime、身份和越界链接。
 rp=subprocess.run(['realpath','--',str(p)],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if rp.returncode:
  state['skipped'].append({'path':k,'reason':'执行前 realpath 无法确认目标'}); continue
 resolved=Path(rp.stdout.strip())
 if not resolved.is_relative_to(T) or resolved==T:
  state['skipped'].append({'path':k,'reason':'执行前 realpath 越界'}); continue
 if subprocess.run(['git','ls-files','--error-unmatch','--',k],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:
  state['skipped'].append({'path':k,'reason':'执行前 Git 检查发现被跟踪'}); continue
 entries=[p]
 if p.is_dir() and not p.is_symlink():
  for base,ds,fs in os.walk(p,followlinks=False): entries.extend(Path(base,n) for n in ds+fs)
 valid=True
 for q in entries:
  s=q.lstat(); old=nodes.get(rel(q))
  if old is None or (s.st_ino,s.st_mtime,s.st_size,s.st_mode)!=(old['ino'],old['mtime'],old['size'],old['mode']) or s.st_mtime>=cutoff:
   valid=False; break
 if not valid:
  state['skipped'].append({'path':k,'reason':'执行前内容变化或新增近期条目'}); continue
 size=int(subprocess.check_output(['du','-s','-B1','--',str(p)],text=True).split()[0])
 if p.is_dir() and not p.is_symlink(): shutil.rmtree(p)
 else: p.unlink()
 state['deleted'].append({'path':k,'allocated_bytes':size,'entries':len(entries)})
 print('DELETED',str(p),'bytes='+str(size),flush=True)
 if len(state['deleted'])%100==0: (C/'state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2))
state['after_status']=subprocess.check_output(['git','status','--porcelain'],text=True)
state['after_bytes']=du(); state['finish_utc']=stamp(time.time())
(C/'state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2))
print('DONE',len(state['deleted']),state['before_bytes'],state['after_bytes'],'status_equal',state['after_status']==before,flush=True)
