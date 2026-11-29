import ast,pathlib
files=['tools/build.py','tools/ci_release.py','tools/ci_gui_dependencies.py']+[f'tools/builder/{n}.py' for n in ['net','application_build','wheels','egg','toolchain','pbs','release','native/bundle']]
for name in files:
 p=pathlib.Path(name);s=p.read_text();lines=s.splitlines(keepends=True);offset=[];pos=0
 for line in lines:offset.append(pos);pos+=len(line)
 edits=[]
 for n in ast.walk(ast.parse(s)):
  if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Name):continue
  if n.func.id not in ['print','RuntimeError']:continue
  for arg in n.args:
   seg=ast.get_source_segment(s,arg)
   if not any(x in seg for x in ['url','cmd','command','exc','result.stdout','result.stderr','label']):continue
   start=offset[arg.lineno-1]+len(lines[arg.lineno-1].encode()[:arg.col_offset].decode());end=offset[arg.end_lineno-1]+len(lines[arg.end_lineno-1].encode()[:arg.end_col_offset].decode())
   edits.append((start,end,'redact('+seg+')'))
 if edits:
  for start,end,repl in sorted(edits,reverse=True):s=s[:start]+repl+s[end:]
  imp='from builder.diagnostics import redact' if name.startswith('tools/ci') or name=='tools/build.py' else ('from ..diagnostics import redact' if '/native/' in name else 'from .diagnostics import redact')
  s=s.replace('from __future__ import annotations','from __future__ import annotations\n\n'+imp,1);p.write_text(s)
