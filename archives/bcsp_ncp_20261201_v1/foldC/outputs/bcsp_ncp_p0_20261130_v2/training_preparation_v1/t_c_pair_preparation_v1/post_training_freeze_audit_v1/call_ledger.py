
import hashlib as H,json,os,socket
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def sha(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def read(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(read(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_T_C_FC780_execution_request_v1.json')
b=read(p);assert sha(b)=='a696cca1cba3039dbc5b1622db65d53cf6555d49b8a708ffe35f55d71096b02e';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];return b

from collections import Counter
raw=read(o/'events.jsonl');e=[json.loads(x) for x in raw.splitlines()]
calls=iter(x for x in e if x['event']=='call')
seen=Counter(dict.fromkeys(('FC_forward','loss','backward','optimizer_step','autograd_grad'),0))
monitor=(1,39,195,390,780)
for i in range(1,781):
 seq=['FC_forward','loss']+(['autograd_grad']*2 if i in monitor else [])+['backward','optimizer_step']
 for k in seq:
  x=next(calls);seen[k]+=1
  assert (x['phase'],x['kind'])==('step_'+str(i),k)
  assert x['counts']==dict(seen,full_forward=0,autograd_grad=seen['autograd_grad'],exposures=8*(i-1),dropped_positions=3*((i-1)//39))
assert next(calls,None) is None
steps=[x['record'] for x in e if x['event']=='step_complete']
assert [r['step'] for r in steps if 'diagnostic' in r]==list(monitor)
assert all(r['lambda_band']==q['lambda_band'] and r['lambda_NCP']==q['lambda_NCP'] and 0<=r['band_value']<float('inf') and 0<=r['keep_value']<float('inf') and len(r['keep_support'])==8 and all(len(row)==4 and min(row)>=0 for row in r['keep_support']) for r in steps)
assert all(abs(r['total_loss']-((r['L0']+q['lambda_band']*r['band_value'])+q['lambda_NCP']*r['keep_value']))<=1e-6*max(1,abs(r['total_loss'])) for r in steps)
print(json.dumps(dict(events_sha256=sha(raw),calls=dict(seen),monitor_steps=monitor,joint_loss_logged_steps=len(steps))))
