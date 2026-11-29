import os,re,json,subprocess
from pathlib import Path
root=Path.cwd();out=root/'.tmp/ci-audit/round9'
tracked=set(subprocess.check_output(['git','ls-files','-z']).decode().split('\0'))
project=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z']).decode().split('\0'));project.discard('');project.add('app/pyproject.toml')
allfiles=[];links=[]
for base,dirs,files in os.walk(root,followlinks=False):
 for name in files:
  p=Path(base)/name;rel=str(p.relative_to(root))
  if p.is_symlink():links.append(rel);continue
  allfiles.append(rel)
(out/'filesystem-files.txt').write_text('\n'.join(sorted(allfiles)))
(out/'symlinks-not-followed.txt').write_text('\n'.join(links))
patterns=[('版本/依赖',r'(?:[<>!=~]=?\s*[\x27\"]?\d+\.\d+)|(?:python-version|PYTHON_STABLE|CYTHON_MIN|supported_cython|requires-python|classifiers)'),('CI/选择策略',r'\b(?:matrix|include|exclude|branches|tags|paths|timeout-minutes|concurrency|retention-days|fetch-depth|fail-fast|continue-on-error|allow-failure|needs|testpaths)\b|^\s*if:'),('skip/xfail',r'\b(?:skipif|skip|xfail|importorskip)\b'),('数值边界/超时',r'(?:[<>]=?\s*\d)|(?:timeout\s*[=:])|(?:\b(?:MAX|MIN|LIMIT|limit|max|min|retry|retries|semaphore|workers)\b)'),('门禁/范围',r'git.*ls-files|rglob|glob\(|ignore_patterns|whitelist|blacklist|allowlist|blocklist|SUPPORTED|TARGETS|稳定版|支持范围|上限|下限|不支持')]
rows=[]
for name in sorted(project):
 p=root/name
 if not p.is_file() or p.is_symlink():continue
 try:s=p.read_text()
 except (UnicodeError,OSError):continue
 for n,line in enumerate(s.splitlines(),1):
  kinds=[k for k,pat in patterns if re.search(pat,line)]
  if kinds:rows.append(dict(file=name,line=n,value=line,kinds=kinds,classification='待逐条语义审核'))
(out/'inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
(out/'inventory.md').write_text('# 全仓候选命中（非已确认限制数）\n\n|文件:行|原文|作用候选|分类状态|\n|---|---|---|---|\n'+'\n'.join('|'+r['file']+':'+str(r['line'])+'|'+r['value'].replace('|','\\|')+'|'+','.join(r['kinds'])+'|'+r['classification']+'|' for r in rows))
summary=dict(filesystem_files=len(allfiles),symlinks_not_followed=len(links),project_files=len(project),candidate_lines=len(rows),candidate_files=len(set(r['file'] for r in rows)),tracked_files=len(tracked)-1)
(out/'scan-summary.json').write_text(json.dumps(summary,indent=2));print(summary)
