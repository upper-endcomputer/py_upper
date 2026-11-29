import json,pathlib,collections,xml.etree.ElementTree as E
p=pathlib.Path('.tmp/optimization-audit');c=json.loads((p/'coverage.json').read_text());r=json.loads((p/'ruff.log').read_text())
print('COVERAGE TOTAL',c['totals']);print('LOW COVERAGE (line only)')
for f,v in c['files'].items():
 s=v['summary'];n=s['num_statements'];pct=100*s['covered_lines']/n if n else 100
 if pct<55 and '/_vendor/' not in f: print(f,round(pct,1),s['covered_lines'],n)
print('RUFF',len(r),dict(collections.Counter(x['code'] for x in r)))
for x in r:
 if x['code'] not in ['E402','E701','E702']:print(x['filename'].split('/snapshot/')[-1],x['location']['row'],x['code'],x['message'])
print('TOP 10 TESTS incl setup teardown')
for x in sorted(E.parse(p/'junit.xml').iter('testcase'),key=lambda x:float(x.get('time')),reverse=True)[:10]:print(x.get('classname'),x.get('name'),x.get('time'))
print('COMMENTS',(p/'comments.log').read_text())
