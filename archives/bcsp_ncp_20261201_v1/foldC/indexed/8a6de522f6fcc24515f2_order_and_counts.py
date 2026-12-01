
import hashlib as H,json,os,socket
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def sha(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def read(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(read(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_R_C_FC780_execution_request_v6.json')
b=read(p);assert sha(b)=='d529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];return b

from collections import Counter
order=json.loads(bound('order'));m=json.loads(bound('manifest'))['folds']['C'];c=J(o/'completion.json')
assert order['fold']=='C' and order['canonical_case_ids']==m['canonical_ids'] and len(order['steps'])==780
raw=read(o/'events.jsonl');events=[json.loads(x) for x in raw.splitlines()]
def E(name):return [x for x in events if x['event']==name]
assert not any(x['event'] in ('failure','training_failure','failure_state') for x in events)
keys=[];steps=E('step_complete');assert len(steps)==780
kinds=('FC_forward','loss','backward','optimizer_step')
calls=E('call');assert len(calls)==3120
seen=Counter()
for i,(s,e) in enumerate(zip(order['steps'],steps),1):
 r=e['record'];assert r['step']==s['step']==i and all(r[k]==s[k] for k in ('epoch','batch_index','case_ids'))
 assert e['arm']=='R' and len(s['case_ids'])==8
 for kind,x in zip(kinds,calls[4*(i-1):4*i]):
  seen[kind]+=1;assert x['phase']=='step_'+str(i) and x['kind']==kind and all(x['counts'][k]==seen[k] for k in kinds)
  assert x['counts']['exposures']==8*(i-1) and x['counts']['dropped_positions']==3*((i-1)//39)
 assert all(r['counts'][k]==i for k in kinds) and r['counts']['exposures']==8*i and r['counts']['dropped_positions']==3*((i-1)//39)
 v=[]
 for cid in s['case_ids']:
  t=m['cases'][cid];h=t['array_hashes']
  assert (t['case_id'],t['fold'],t['role'])==(cid,'C','train')
  v.append(dict(case_id=cid,source_id=t['source_id'],cache=t['cache_sha256'],H=h['H'],Q=h['Q'],G=t['target_sha256'],labels=h['labels']))
 keys.append(sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode()))
assert keys==order['batch_content_sha256_by_step']
ep=E('epoch_complete');assert len(ep)==20 and [x['drops'] for x in ep]==order['drops']
assert [x['counts']['dropped_positions'] for x in ep]==list(range(3,61,3))
done=E('training_complete');assert len(done)==1 and done[0]['counts']==c['counts']==q['counts']==ep[-1]['counts']
assert done[0]['checkpoint']==c['checkpoint']
f=E('formal630_binding');assert len(f)==1 and f[0]['all780_content_keys_verified'] and f[0]['initial_rng_sha256']==q['bindings']['initial_rng']['sha256']
print(json.dumps(dict(events_sha256=sha(raw),steps=len(steps),calls=dict(seen),epochs=len(ep),counts=c['counts'],batch_content_keys_sha256=sha(json.dumps(keys,separators=(',',':')).encode()))))
