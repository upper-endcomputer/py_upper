import ast,pathlib,json,subprocess,collections
r=pathlib.Path.cwd();a=r/'.tmp/optimization-audit';fs=[pathlib.Path(x) for x in subprocess.check_output(['git','ls-files','*.py'],text=True).splitlines()];groups=collections.defaultdict(list);edges=[]
for p in fs:
 t=ast.parse(p.read_text())
 for n in ast.walk(t):
  b=getattr(n,'body',None)
  if isinstance(b,list):
   for i in range(len(b)-3):
    chunk=b[i:i+4]
    if all(isinstance(x,ast.stmt) for x in chunk) and sum(getattr(x,'end_lineno',0)-x.lineno+1 for x in chunk)>=10:
     groups[ast.dump(ast.Module(body=chunk,type_ignores=[]),include_attributes=False)].append(f'{p}:{chunk[0].lineno}')
(a/'duplicate-blocks.json').write_text(json.dumps([sorted(set(v)) for v in groups.values() if len(set(v))>1],indent=2))
print('duplicate 4 statement blocks >=10 lines',len(json.loads((a/'duplicate-blocks.json').read_text())))
print((a/'duplicate-blocks.json').read_text()[:2500])
