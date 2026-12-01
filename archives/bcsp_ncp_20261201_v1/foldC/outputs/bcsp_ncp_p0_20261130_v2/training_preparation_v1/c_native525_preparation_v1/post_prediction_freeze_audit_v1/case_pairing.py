
import hashlib as H,json,os,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-o1g2ql-0',1000)
def h(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def raw(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(raw(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_C_native525_20261201_v1/NCP_NRSKT_C_native525_execution_request_v1.json')
b=raw(p);qh=h(b);assert qh=='2217d0d93b1f63443a3d9a313417fd7564035b97bd2bad89d44d5aacf65cd9c0';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=raw(r['path']);assert len(b)==r['bytes'] and h(b)==r['sha256'];return json.loads(b)

s=bound('scope');arms=list('NRSKT');ids=s['case_ids'];assert s['arms']==q['arms']==arms and len(ids)==len(set(ids))==105
manifest=raw(o/'manifest.jsonl');events=raw(o/'events.jsonl')
m=[json.loads(x) for x in manifest.splitlines()];e=[json.loads(x) for x in events.splitlines()]
expected=[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(arms) for j,c in enumerate(ids)]
assert len(m)==len(e)==len(expected)==525 and expected==s['schedule']
inputs={r['case_id']:r for r in s['inputs']};assert len(inputs)==105 and set(inputs)==set(ids)
for v,r,x in zip(expected,m,e):
 c=v['case_id'];a=v['arm'];u=inputs[c]
 assert x==dict(v,event='forward_claim',counts=dict(forward=v['index']))
 assert all(r[k]==v[k] for k in v) and r['fold']=='C'
 assert r['member']=='predictions/'+a+'_C__'+c+'.npz'
 assert all(r[k]==u[k] for k in ('source_id','normalization','partial_array_sha256')) and r['input_sha256']==u['input']['sha256']
 assert r['checkpoint_sha256']==s['checkpoints'][a]['sha256'] and r['donor_seed']==s['donor_seed']
 assert r['refinement_seed']==(None if a=='N' else s['refinement_seed'])
 assert (r['FC_input_shape'],r['FC_calls'],r['SSM_calls'],r['MultiheadAttention_calls'])==([1,256,384],1,36,0)
h_same=sum(len({m[i*105+j]['FC_input_sha256'] for i in range(5)})==1 for j in range(105))
print(json.dumps(dict(arms=arms,cases=105,sources=len({r['source_id'] for r in m}),paired=525,claims=525,common_FC_input_cases=h_same,manifest_sha256=h(manifest),events_sha256=h(events))))
