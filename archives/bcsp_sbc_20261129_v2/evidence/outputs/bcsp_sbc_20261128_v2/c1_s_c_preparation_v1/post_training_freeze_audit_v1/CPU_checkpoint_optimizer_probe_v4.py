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
assert i['optimizer']['state']=={} and i['optimizer']['param_groups']==f['optimizer']['param_groups']
groups=f['optimizer']['param_groups'];assert len(groups)==1;g=groups[0]
assert (g['lr'],g['betas'],g['eps'],g['weight_decay'])==(3e-5,(.9,.999),1e-8,.01)
assert len(g['params'])==len(f['optimizer']['state'])==4
steps=[]
for ident,t in zip(g['params'],i['FC'].values()):
 s=f['optimizer']['state'][ident];steps.append(float(s['step']))
 assert steps[-1]==780 and s['exp_avg'].shape==s['exp_avg_sq'].shape==t.shape
 assert bool(torch.isfinite(s['exp_avg']).all()) and bool(torch.isfinite(s['exp_avg_sq']).all()) and bool((s['exp_avg_sq']>=0).all())
assert sha(fp)=='77188ad23d489c5c919b1140ec761d1211f925945615174362ae9ec9096304da' and sha(ip)=='2c5dbc01151e06ddf9a457e86b9a3a5c38571faab3e5ffc956a290a4057b4acf' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_OPTIMIZER_PASS',checkpoint_sha256='77188ad23d489c5c919b1140ec761d1211f925945615174362ae9ec9096304da',initial_sha256='2c5dbc01151e06ddf9a457e86b9a3a5c38571faab3e5ffc956a290a4057b4acf',
 optimizer_steps=steps,optimizer_groups=groups,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
