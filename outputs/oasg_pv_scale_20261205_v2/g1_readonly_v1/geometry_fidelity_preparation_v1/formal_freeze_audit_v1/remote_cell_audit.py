"""Read-only cross-check of the per-cell records and saved physical occupancy."""
import collections,hashlib,json
from pathlib import Path

root=Path('/home/jovyan/pv_scale_sap/g1_geometry_q_v1')
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=read(root/'completion.json')
records=[]
reason=collections.Counter()
for i,x in enumerate(c['cases'],1):
 p=root/f"{i:02d}_{x['name']}_{x['count']}"
 local=read(p/'completion.json')
 assert x==local
 g=p/'geometry.json'
 assert sha(g)==x['geometry_sha256']
 j=read(g)
 assert j['status']==x['status']
 a=p/'occupancy.npy'
 if j['status']=='INVALID_MESH':
  assert not a.exists() and x['occupancy_sha256'] is None
  reason[j['reason']]+=1
 else:
  assert x['occupancy_sha256']==j['occupancy_sha256']
  assert j['mesh_mm_sha256']==x['levels'][-1]['mesh_sha256']
  assert a.is_file() and bool(j['metrics']['pass'])==(j['status']=='PASS')
 evidence=j.get('evidence',j.get('mesh_evidence',{}))
 records.append([p.name,j['status'],j.get('reason'),evidence.get('vertices'),evidence.get('triangles'),sha(a) if a.exists() else None])
assert len(records)==25
gates={str(n):all(x['status']=='PASS' for x in c['cases'][:24] if x['count']==n) for n in (8192,16384,32768)}
assert gates==c['all_8_geometry_pass_by_count']
repeat={k:c['fixed_repeat'][k] for k in ('same_status','same_mesh_bytes','same_occupancy')}
a,b=c['cases'][0],c['cases'][-1]
assert repeat==dict(same_status=a['status']==b['status'],same_mesh_bytes=a['levels'][-1]['mesh_sha256']==b['levels'][-1]['mesh_sha256'],same_occupancy=None)
print(json.dumps(dict(status='PASS',rows=records,invalid_reason_all25=reason,density_gates=gates,fixed_repeat=repeat),separators=(',',':')))
