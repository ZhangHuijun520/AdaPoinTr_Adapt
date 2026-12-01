
import hashlib as H,json,os,socket
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def sha(b):return H.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents));return p
def read(p):
 p=clean(p);assert p.is_file();return p.read_bytes()
def J(p):return json.loads(read(p))
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_D_FC780_o1g2ql_20261201_v1/NCP_T_D_FC780_execution_request_v1.json')
b=read(p);assert sha(b)=='ddfa792e63f65f800904c4ec40c05002d4791c4ca048d8cb7b6375a9036135d1';q=json.loads(b);o=clean(q['output'])
def bound(k):
 r=q['bindings'][k];b=read(r['path']);assert len(b)==r['bytes'] and sha(b)==r['sha256'];return b

import io,pickle,sys
sys.path.insert(0,q['parent']['site_packages'])
import numpy as np
import torch
def load(b):return torch.load(io.BytesIO(b),map_location='cpu',weights_only=True)
f=load(bound('initial_rng'));raw=read(o/'initial-FC-state.pth');s=load(raw)
j=json.loads(bound('initial'));c=J(o/'completion.json')
fp=j['model_fingerprint_before_FC_unfreeze'];assert f['fingerprint']==s['fingerprint']==c['before']==fp
assert s['request_sha256']=='ddfa792e63f65f800904c4ec40c05002d4791c4ca048d8cb7b6375a9036135d1' and s['mother']==f['mother']==q['checkpoint']
assert s['optimizer']['state']==f['optimizer']['state']=={}
aft=c['after']['state'];old=fp['state'];assert set(aft)==set(old)
changed={k for k in old if aft[k]!=old[k]}
assert changed=={k for k,v in c['FC_changed'].items() if v} and changed and changed<=set(s['FC'])
assert s['FC'].keys()==f['FC'].keys() and len(s['FC'])==4
for k,t in s['FC'].items():
 assert torch.equal(t,f['FC'][k]) and sha(t.contiguous().numpy().tobytes())==fp['state'][k]
for k in ('python_RNG','numpy_RNG'):assert s[k]==f[k]
assert torch.equal(s['torch_CPU_RNG'],f['torch_CPU_RNG'])
a=s['torch_CUDA_RNG'];g=f['torch_CUDA_RNG'];assert len(a)==len(g)==1 and torch.equal(a[0],g[0])
n=s['numpy_RNG'];rng=[s['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),s['torch_CPU_RNG'].numpy(),a[0].numpy()]
digest=sha(pickle.dumps(rng,protocol=4));assert digest==j['starting_RNG_sha256']==fp['rng']
assert not torch.cuda.is_initialized()
print(json.dumps(dict(initial_sha256=sha(raw),initial_FC_keys=sorted(s['FC']),starting_rng_sha256=digest,RNG_values_match_frozen=True,empty_optimizer_state=True,changed_FC_tensors=sorted(changed),frozen_non_FC_tensors=len(old)-len(s['FC']),CUDA_initialized=False)))
