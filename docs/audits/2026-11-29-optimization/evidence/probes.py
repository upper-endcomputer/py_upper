import sys,pathlib,typing,io,contextlib,urllib.error,urllib.request,json
from unittest.mock import patch
r=pathlib.Path.cwd();a=r/'.tmp/optimization-audit';sys.path.insert(0,str(r/'tools'))
from builder import verify,net
out={}
try:typing.get_type_hints(verify.egg_for_stage)
except AttributeError:
 for name,obj in vars(verify).items():
  if callable(obj) and 'EggConfig' in str(getattr(obj,'__annotations__',{})):
   try:typing.get_type_hints(obj)
   except Exception as e:out['annotation']={'function':name,'error':str(e)}
except Exception as e:out['annotation']=str(e)
stream=io.StringIO();req=urllib.request.Request('https://example.invalid/input?token=AUDIT_SYNTHETIC_TOKEN')
with patch.object(net.urllib.request,'urlopen',side_effect=[urllib.error.URLError('simulated'),io.BytesIO(b'ok')]),patch.object(net.time,'sleep'),contextlib.redirect_stdout(stream):
 net.open_url(req).close()
out['synthetic_log']=stream.getvalue();(a/'probes.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
