"""Exact bounded read batches of known OASG assets, then shallow known-root metadata."""
from pathlib import Path,PurePosixPath
import importlib.util
import json
import hashlib
D=Path(__file__).resolve().parent; ROOT=D.parents[2]
s=importlib.util.spec_from_file_location('read_only_probe',D/'read_server_v1.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
load=lambda p:json.loads(p.read_bytes())
q=load(ROOT/'outputs/bcsp_oasg_20261124_v1/seed2_training_v1/OASG_seed2_A_D_training_execution_request_v1.json')
mapping=load(ROOT/'outputs/p1pub/archives/bcsp_ejtc_20261128_v1/dependency_source_mapping_v1.json')
lookup={x['remote_path']:ROOT/x['archived_path'] for x in mapping}
scope=load(lookup[q['parent_scope']['path']])
rows=q['dependencies']+q['provider']+list(q['implementation'].values())+[q[k] for k in ('parent_scope','static_config','fold','point_manifest')]
for x in scope['bindings']['candidate']+scope['bindings']['isolated_model_project_sources']:
    rows.append(dict(path=str(PurePosixPath(q['model_root'])/x.get('relative_target',x.get('relative_path'))),bytes=x['bytes'],sha256=x['sha256']))
x=scope['bindings']['base_config']; rows.append(dict(path=q['model_root']+'/base_model.yaml',bytes=x['bytes'],sha256=x['sha256']))
pilot=load(ROOT/'outputs/bcsp_lgcs_p0_20261129_v2/implementation_freeze_v1/A_first2_real_pilot_scope_DRAFT_v1.json')
for x in pilot['cases']:
    rows.append(dict(path=q['data_root']+'/points/'+x['case_id']+'_8192.npz',bytes=x['point']['bytes'],sha256=x['point']['sha256']))
rows.append(dict(path=q['output']+'/ckpt-last.pth',bytes=pilot['checkpoint']['bytes'],sha256=pilot['checkpoint']['sha256']))
unique={}
for x in rows:
    x={k:x[k] for k in ('path','bytes','sha256')}
    assert x['path'] not in unique or unique[x['path']]==x
    unique[x['path']]=x
rows=sorted(unique.values(),key=lambda x:x['path'])
m.put(D/'expected_remote_assets_v1.json',dict(files=rows))
results=[]
for start in range(0,len(rows),4):
    code='''import hashlib,stat
rows=ROWS
out=[]
for r in rows:
 p=Path(r['path']); item=dict(expected=r,exists=os.path.lexists(p))
 if p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)):
  a=p.stat();h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  b=p.stat();item.update(bytes=b.st_size,sha256=h.hexdigest(),stable=(a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns))
  item['match']=item['stable'] and item['bytes']==r['bytes'] and item['sha256']==r['sha256']
 else:item['match']=False
 out.append(item)
print(json.dumps(dict(files=out)))
'''.replace('ROWS',repr(rows[start:start+4]))
    result=m.probe('assets_batch_'+str(start//4+1).zfill(2),code)
    results+=result['files']
targets=m.probe('targets_and_roots_v1',"""roots=['/home/jovyan/datasets','/home/jovyan/adapointr_work/PoinTr/data']
inventory=[]
for root in roots:
 p=Path(root); children=sorted(x.name for x in p.iterdir())[:100] if p.is_dir() else []
 inventory.append(dict(root=root,children=children))
targets=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1','/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1']
out=[]
for target in targets:
 p=Path(target);out.append(dict(path=target,absent=not os.path.lexists(p),parent_is_dir=p.parent.is_dir(),parent_canonical=p.parent.resolve()==p.parent,parent_writable=os.access(p.parent,os.W_OK|os.X_OK),ancestor_symlinks=[str(x) for x in p.parents if x.is_symlink()]))
print(json.dumps(dict(known_roots=inventory,targets=out)))
""")
m.put(D/'asset_readiness_inventory_v1.json',dict(files=results,total=len(results),matched=sum(x['match'] for x in results),missing=[x['expected']['path'] for x in results if not x['exists']],mismatches=[x['expected']['path'] for x in results if x['exists'] and not x['match']],targets=targets,server_writes=0,model_imports=0))
print(json.dumps(dict(total=len(results),matched=sum(x['match'] for x in results),missing=sum(not x['exists'] for x in results),mismatch=sum(x['exists'] and not x['match'] for x in results))))
