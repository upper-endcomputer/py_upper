import os,re,json,gzip,time,collections
from pathlib import Path
root=Path.cwd();dest=root/'.tmp/ci-audit/round9/all-content-hits.jsonl.gz'
pattern=re.compile(r'(?:[<>!=~]=?\s*[\x27\"]?\d+(?:\.\d+)?)|(?:\b(?:timeout|timeout-minutes|concurrency|retention-days|fetch-depth|fail-fast|continue-on-error|allow-failure|skipif|xfail|importorskip|branches|branches-ignore|paths-ignore|tags-ignore|testpaths|requires-python|python-version|classifiers|target-version|matrix|exclude|include)\b)|(?:[A-Z_]*(?:MAX|MIN|LIMIT|VERSION|KEEP|ATTEMPTS|TIMEOUT|RETRIES)[A-Z_]*\s*=)')
exts={'.py','.yml','.yaml','.toml','.cfg','.ini','.txt','.json','.lock','.md','.spec','.sh','.ps1','.cmd','.bat','.c','.cpp','.h'}
files=[];other=links=0
for base,dirs,names in os.walk(root,followlinks=False):
 for name in names:
  p=Path(base)/name
  if p.is_symlink():links+=1;continue
  if p.suffix in exts or name in {'CMakeLists.txt','Dockerfile','Makefile'}:files.append(p)
  else:other+=1
counts=collections.Counter();kinds=collections.Counter();started=time.monotonic()
with gzip.open(dest,'wt',encoding='utf-8') as out:
 for p in files:
  rel=p.relative_to(root).as_posix();bucket=rel.split('/')[0]
  try:
   with p.open(encoding='utf-8',errors='replace') as f:
    for n,line in enumerate(f,1):
     if pattern.search(line):
      counts[bucket]+=1
      out.write(json.dumps({'file':rel,'line':n,'value':line.rstrip()},ensure_ascii=False)+'\n')
   kinds[bucket]+=1
  except (OSError,ValueError) as e:out.write(json.dumps({'file':rel,'error':str(e)})+'\n')
summary=dict(scanned_text_files=len(files),other_files=other,symlinks_not_followed=links,hits=sum(counts.values()),hits_by_root=dict(counts),files_by_root=dict(kinds),seconds=round(time.monotonic()-started,2))
(root/'.tmp/ci-audit/round9/all-content-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False,indent=2))
