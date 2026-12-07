"""Read-only replay of the frozen G1-Q execution ledgers and level assets."""
import hashlib,json,math
from pathlib import Path

root=Path('/home/jovyan/pv_scale_sap/g1_geometry_q_v1')
stage=Path('/tmp/pv_scale_sap_nv0dr7_v1/g1_geometry_q_transport_v1')
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(stage/'request.json')
c=read(root/'completion.json')
s=read(root/'started.json')
digest=sha(stage/'request.json')
assert digest==s['request_sha256']==c['request_sha256']=='e1574cc5567afe9dd9a0ca724a149dc0cafd42253574ddc05c88976e71eb9b66'
assert c['status']=='COMPLETED' and c['error'] is None and c['unstarted']==[]
assert r['jobs']==s['jobs']==[[x['name'],x['count']] for x in c['cases']] and len(c['cases'])==25
t=stage/'transform_receipt.json'
assert sha(t)==r['pins'][str(t)]
t=read(t)
ledgers,updates,rows,mesh,logs=0,0,0,0,0
peak={'gpu':0,'allocated':0,'reserved':0,'memory_low_kib':10**12,'output':0}
seconds={'sap':0.,'score':0.,'slowest_level_s':0.,'slowest_score_s':0.}
for i,x in enumerate(c['cases'],1):
 p=root/f"{i:02d}_{x['name']}_{x['count']}"
 assert [y['resolution'] for y in x['levels']]==r['levels']==[32,64,128]
 for y in x['levels']:
  z=p/f"res_{y['resolution']}"
  ledger=z/'ledger.json'
  assert sha(ledger)==y['ledger_sha256']
  l=read(ledger)
  assert sha(z/'vis/mesh/1000.ply')==y['mesh_sha256']==l['mesh_sha256']
  assert sha(z.with_suffix('.log'))==y['resources']['log_sha256']
  n=x['count']
  assert l['normalized_xyz_sha256']==t['cases'][x['name']]['normalized_sha256'][str(n)]
  assert l['full_target_losses']==len(l['losses'])==len(l['source_rows'])==1001 and l['target_rows']==n
  assert all(math.isfinite(v) for v in l['losses'])
  assert l['source_rows']==[20000]*201+[22000]*200+[24000]*200+[26000]*200+[28000]*200
  assert l['resample_after_epoch']==[200,400,600,800] and l['exports_at_epoch']==[0,1000]
  ledgers+=1;updates+=1001;rows+=n*1001;mesh+=1;logs+=1
  peak['allocated']=max(peak['allocated'],l['peak_torch_cuda_allocated_bytes'])
  peak['reserved']=max(peak['reserved'],l['peak_torch_cuda_reserved_bytes'])
  seconds['sap']+=y['resources']['seconds']
  seconds['slowest_level_s']=max(seconds['slowest_level_s'],y['resources']['seconds'])
 y=x['score_resources']
 assert sha(p/'score.log')==y['log_sha256']; logs+=1
 seconds['score']+=y['seconds']
 seconds['slowest_score_s']=max(seconds['slowest_score_s'],y['seconds'])
 for v in [q['resources'] for q in x['levels']]+[y]:
  peak['gpu']=max(peak['gpu'],v['peak_device_used_mib_sampled'])
  peak['memory_low_kib']=min(peak['memory_low_kib'],v['min_host_available_kib_sampled'])
  peak['output']=max(peak['output'],v['total_output_bytes_sampled'])
assert ledgers==mesh==75 and logs==100 and updates==75075
assert c['elapsed_seconds']<r['limits']['wall_seconds'] and peak['output']<=r['limits']['output_bytes']
assert peak['gpu']<r['limits']['gpu_used_ceiling_mib'] and peak['memory_low_kib']>=r['limits']['host_mem_floor_kib']
assert seconds['slowest_level_s']<r['limits']['per_level_seconds'] and seconds['slowest_score_s']<r['limits']['per_score_seconds']
print(json.dumps(dict(status='PASS',request_sha256=digest,started_sha256=sha(root/'started.json'),completion_sha256=sha(root/'completion.json'),ledgers=ledgers,meshes=mesh,logs=logs,updates=updates,full_target_row_exposures=rows,wall_s=c['elapsed_seconds'],resource=peak,seconds=seconds),separators=(',',':')))
