
import hashlib as H,json,os,socket,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-o1g2ql-0',1000)
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
def h(b):return H.sha256(b).hexdigest()
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_D_native525_20261201_v1/NCP_NRSKT_D_native525_execution_request_v1.json');b=p.read_bytes();assert h(b)=='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e';q=json.loads(b)
def exact(r):
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p)
 d=H.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):d.update(b)
 t=p.stat();assert d.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns),str(p)
 return p

def load(r):
 b=exact(r).read_bytes();assert h(b)==r['sha256'];return json.loads(b)
s=load(q['bindings']['scope']);m=load(q['bindings']['matrix']);fold=load(q['parent']['fold'])['folds']['D']
ids=fold['dev_case_ids'];assert len(ids)==len(set(ids))==105 and len(fold['dev_sources'])==21
assert not set(ids)&set(fold['train_case_ids']) and not set(fold['dev_sources'])&set(fold['train_sources'])
a=list('NRSKT');assert q['arms']==s['arms']==a and s['case_ids']==ids and q['fold']==s['fold']=='D'
assert q['counts']==s['counts'] and q['counts']['forward']==525 and all(v==0 for k,v in q['counts'].items() if k!='forward')
assert s['schedule']==[dict(index=i*105+j+1,arm=x,case_id=c) for i,x in enumerate(a) for j,c in enumerate(ids)]
assert m['status']=='NCP_FOLD_D_RS_KT_TRAINING_FREEZE_PASS' and set(m['arms'])==set('RSKT')
assert m['counts']['optimizer_step']==3120 and not m['prediction_authorized']
r={x['path']:x for x in q['reused_assets']}
for x in [*(e['input'] for e in s['inputs']),*s['checkpoints'].values()]:assert r[x['path']]==x
assert [e['case_id'] for e in s['inputs']]==ids
for arm,x in m['arms'].items():
 assert x['checkpoint']==s['checkpoints'][arm] and x['counts']==s['training_counts'][arm]
 assert x['request_sha256']==s['training_request_sha256'][arm] and x['final_state_map_sha256']==s['full_state_map_sha256'][arm]
print(json.dumps(dict(cases=105,sources=21,arms=a,forward=525,checkpoints=s['checkpoints'])))
