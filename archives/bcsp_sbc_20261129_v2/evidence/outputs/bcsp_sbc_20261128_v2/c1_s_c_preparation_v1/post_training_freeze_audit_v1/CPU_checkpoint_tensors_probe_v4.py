import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/SBC_S_C_FC780_execution_request_vtsubp_v1.json');assert sha(p)=='8e226e23583bfbe7272cd4a8676de9efccea0717e5154b968dc9ffecf5e3ad4a';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','cbcc174d7ab34a65721a7253d0313dbd87bc80c7a0f9ac98541ab98b58a634ca');ip=exact('initial-FC-state.pth','2c5dbc01151e06ddf9a457e86b9a3a5c38571faab3e5ffc956a290a4057b4acf');fp=exact('ckpt-last.pth','77188ad23d489c5c919b1140ec761d1211f925945615174362ae9ec9096304da')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['fold']=='C'
assert f['step']==780 and f['epoch']==19 and f['arm']=='S' and f['request_sha256']=='8e226e23583bfbe7272cd4a8676de9efccea0717e5154b968dc9ffecf5e3ad4a' and f['counts']==c['counts']
def th(t):return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()
actual={n:th(t) for n,t in f['base_model'].items()};assert actual==c['after']['state'] and f['fingerprint']==c['after']
fc={n:th(t) for n,t in i['FC'].items()};assert len(fc)==4 and sum(t.numel() for t in i['FC'].values())==442976
assert all(v==c['before']['state'][n] for n,v in fc.items()) and i['fingerprint']==c['before']
assert all(actual[n]==v for n,v in c['before']['state'].items() if n not in fc)
changed={n:actual[n]!=v for n,v in fc.items()};assert changed==c['FC_changed'] and any(changed.values())
assert sha(fp)=='77188ad23d489c5c919b1140ec761d1211f925945615174362ae9ec9096304da' and sha(ip)=='2c5dbc01151e06ddf9a457e86b9a3a5c38571faab3e5ffc956a290a4057b4acf' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_TENSORS_PASS',checkpoint_sha256='77188ad23d489c5c919b1140ec761d1211f925945615174362ae9ec9096304da',initial_sha256='2c5dbc01151e06ddf9a457e86b9a3a5c38571faab3e5ffc956a290a4057b4acf',
 state_map_sha256=hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),state_tensors=len(actual),
 FC_changed=changed,initial_FC_hashes=fc,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
