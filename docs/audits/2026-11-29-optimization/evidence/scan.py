import ast,pathlib,subprocess,json,collections
r=pathlib.Path.cwd(); a=r/'.tmp/optimization-audit'
files=[pathlib.Path(x) for x in subprocess.check_output(['git','ls-files'],text=True).splitlines()]
py=[p for p in files if p.suffix=='.py']; trees={p:ast.parse(p.read_text()) for p in py}
prod=[p for p in py if str(p).startswith(('app/src/','tools/')) and '/vendor/' not in str(p) and '/_vendor/' not in str(p)]
def mod(p):
 s=str(p).removesuffix('.py').replace('/','.'); s=s.removeprefix('app.src.').removeprefix('tools.'); return s.removesuffix('.__init__')
mods={mod(p):p for p in prod}; graph={m:set() for m in mods}; imports=[]; funcs=[]; dup=collections.defaultdict(list); bare=[]; swallowed=[]; refs=collections.Counter()
for p,t in trees.items():
 for n in ast.walk(t):
  if isinstance(n,ast.Name):refs[n.id]+=1
  if isinstance(n,ast.Attribute):refs[n.attr]+=1
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   if p in prod: funcs.append((n.end_lineno-n.lineno+1,str(p),n.lineno,n.name))
   if n.end_lineno-n.lineno>=7: dup[ast.dump(ast.Module(body=n.body,type_ignores=[]),include_attributes=False)].append(f'{p}:{n.lineno}:{n.name}')
  if isinstance(n,ast.ExceptHandler) and p in prod:
   if n.type is None:bare.append(f'{p}:{n.lineno}')
   if all(isinstance(b,ast.Pass) for b in n.body):swallowed.append(f'{p}:{n.lineno}:{ast.unparse(n.type) if n.type else "bare"}')
  if isinstance(n,(ast.Import,ast.ImportFrom)) and p in prod:
   base=mod(p).split('.') if p.name=='__init__.py' else mod(p).split('.')[:-1]
   names=[x.name for x in n.names] if isinstance(n,ast.Import) else [('.'.join(base[:len(base)-n.level+1])+'.' if n.level else '')+(n.module or '')]
   if isinstance(n,ast.ImportFrom): names += [names[0]+'.'+x.name for x in n.names]
   for name in names:
    imports.append((str(p),n.lineno,name))
    if name in mods:graph[mod(p)].add(name)
# SCC Tarjan
idx={};low={};stack=[];on=set();scc=[]
def visit(v):
 idx[v]=low[v]=len(idx);stack.append(v);on.add(v)
 for w in graph[v]:
  if w not in idx:visit(w);low[v]=min(low[v],low[w])
  elif w in on:low[v]=min(low[v],idx[w])
 if low[v]==idx[v]:
  c=[]
  while True:
   w=stack.pop();on.remove(w);c.append(w)
   if w==v:break
  if len(c)>1:scc.append(c)
for v in graph:
 if v not in idx:visit(v)
data={'python_files':len(py),'production_modules':len(prod),'edges':sum(map(len,graph.values())),'cycles':scc,'app_base_imports':[x for x in imports if x[0].startswith('app/') and x[2].split('.')[0] in ['builder','tools','appbuild','deva','ai_upper']],'long_files':sorted([(len(p.read_text().splitlines()),str(p)) for p in prod],reverse=True)[:15],'long_functions':sorted(funcs,reverse=True)[:20],'duplicate_functions':[v for v in dup.values() if len(v)>1],'bare_except':bare,'pass_handlers':swallowed,'unreferenced_candidates':[f'{p}:{n.lineno}:{n.name}' for p in prod for n in ast.walk(trees[p]) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and not n.name.startswith('_') and refs[n.name]==0]}
(a/'static.json').write_text(json.dumps(data,ensure_ascii=False,indent=2));(a/'imports.json').write_text(json.dumps({k:sorted(v) for k,v in graph.items()},indent=2));print(json.dumps(data,ensure_ascii=False,indent=2))
sizes=[]
for root in ['dist','build','runtimes']:
 ps=[p for p in pathlib.Path(root).rglob('*') if p.is_file() and not p.is_symlink()];sizes.append((root,len(ps),sum(p.stat().st_size for p in ps)))
large=sorted([(p.stat().st_size,str(p)) for p in pathlib.Path('dist').rglob('*') if p.is_file()],reverse=True)[:20]
(a/'sizes.json').write_text(json.dumps({'totals':sizes,'largest_dist':large},indent=2))
