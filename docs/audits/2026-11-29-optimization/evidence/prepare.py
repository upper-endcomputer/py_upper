import pathlib,subprocess,shutil,json,os
r=pathlib.Path.cwd(); a=r/'.tmp/optimization-audit'; s=a/'snapshot'; s.mkdir(exist_ok=True)
files=subprocess.check_output(['git','ls-files','-z'],text=True).split('\0')
for f in filter(None,files):
 p=r/f; q=s/f
 if p.is_file(): q.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,q)
shutil.copy2(r/'app/pyproject.toml',s/'app/pyproject.toml')
subprocess.run(['git','init','-q',str(s)],check=True)
subprocess.run(['git','add','.'],cwd=s,check=True)
print('snapshot copied tracked files and local app config; no commit')
