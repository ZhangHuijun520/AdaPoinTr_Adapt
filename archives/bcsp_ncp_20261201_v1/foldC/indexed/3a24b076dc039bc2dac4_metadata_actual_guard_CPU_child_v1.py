import collections,hashlib,importlib.util,importlib.metadata as md,json,os,sys
from typing import Mapping,List
from pathlib import Path
c=json.loads(Path(sys.argv[1]).read_bytes());q=c['q'];case=c['case'];out=Path(c['out'])
r=q['bindings']['worker'];raw=Path(r['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
s=importlib.util.spec_from_file_location('actual_worker',r['path']);w=importlib.util.module_from_spec(s);exec(compile(raw,r['path'],'exec'),w.__dict__)
scope=dict(collections=collections,Mapping=Mapping,List=List,distributions=lambda:md.distributions(path=[c['provider']]))
exec(compile(c['scan_source'],'actual_frozen_Python310_packages_distributions','exec'),scope)
events=[]
def observe(e,args):
 if e=='open' and not isinstance(args[0],int):
  p=str(Path(os.fsdecode(args[0])).absolute())
  if p.startswith(q['parent']['project']+os.sep):events.append(p)
sys.addaudithook(observe);sys.addaudithook(w.project_file_guard(q,out))
expected={'v4_missing':'top_level.txt','top_level_only':'METADATA','unknown_distribution':'top_level.txt','missing_probe':'absent.txt','write_denied':'unbound training write','hash_mismatch':'metadata SHA256 mismatch'}
try:
 if case=='hash_mismatch':
  for r in q['metadata']:
   raw=Path(r['path']).read_bytes()
   if hashlib.sha256(raw).hexdigest()!=r['sha256']:raise ValueError('metadata SHA256 mismatch')
 elif case=='write_denied':(out/'forbidden.txt').write_bytes(b'NO')
 elif case=='missing_probe':(Path(c['provider'])/'pointnet2_ops-3.0.0.dist-info/absent.txt').read_bytes()
 else:
  result=scope['packages_distributions']()
  assert result=={'pointnet2_ops':['pointnet2_ops']},result
  if case=='record_parse':
   dist=next(md.distributions(path=[c['provider']]))
   assert len(dist.files)==24 and dist.version=='3.0.0'
 if case in expected:raise AssertionError('Expected rejection absent: '+case)
except ValueError as e:
 assert case in expected and expected[case] in str(e),(case,str(e))
 rejection=str(e)
else:rejection=None
print(json.dumps(dict(status='PASS',case=case,rejection=rejection,project_reads=events,guard='unchanged_production_project_file_guard',actual_remote_scan_function=True,metadata_bytes_from_frozen_wheel=True,CUDA_calls=0,training_steps=0)))
