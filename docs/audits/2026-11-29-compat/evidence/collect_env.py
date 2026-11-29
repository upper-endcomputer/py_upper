import subprocess,pathlib,json,os
p=pathlib.Path('.tmp/optimization-audit/compat').resolve()
for d in sorted(p.iterdir()):
 py=d/'venv/bin/python'
 if not py.is_file():continue
 cmd=[str(py),'-c','import json,sys,platform; from importlib.metadata import distributions; print(json.dumps(dict(python=sys.version,platform=platform.platform(),packages={d.metadata["Name"]:d.version for d in distributions()}),indent=2))']
 result=subprocess.run(cmd,capture_output=True,text=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'));(d/'environment.json').write_text(result.stdout if result.returncode==0 else result.stderr)
print('environment snapshots saved')
