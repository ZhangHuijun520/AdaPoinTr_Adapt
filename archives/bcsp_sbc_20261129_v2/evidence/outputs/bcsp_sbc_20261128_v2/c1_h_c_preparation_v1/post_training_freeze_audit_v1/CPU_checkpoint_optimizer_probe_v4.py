import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/SBC_H_C_FC780_execution_request_vtsubp_v1.json');assert sha(p)=='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','2edfb6a064c274e33258db18fe40e536b9e756d991d542d039096782391c043a');ip=exact('initial-FC-state.pth','c6bbdb5accdc3f33daead250fe75ab5ba7687a6e01b30ba9e95a17895e82ad90');fp=exact('ckpt-last.pth','34c2bbcb18cdcaedbba634b511240ca02860bb36c59f901567e6ecf485ec255c')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['fold']=='C'
assert f['step']==780 and f['epoch']==19 and f['arm']=='H' and f['request_sha256']=='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55' and f['counts']==c['counts']
assert i['optimizer']['state']=={} and i['optimizer']['param_groups']==f['optimizer']['param_groups']
groups=f['optimizer']['param_groups'];assert len(groups)==1;g=groups[0]
assert (g['lr'],g['betas'],g['eps'],g['weight_decay'])==(3e-5,(.9,.999),1e-8,.01)
assert len(g['params'])==len(f['optimizer']['state'])==4
steps=[]
for ident,t in zip(g['params'],i['FC'].values()):
 s=f['optimizer']['state'][ident];steps.append(float(s['step']))
 assert steps[-1]==780 and s['exp_avg'].shape==s['exp_avg_sq'].shape==t.shape
 assert bool(torch.isfinite(s['exp_avg']).all()) and bool(torch.isfinite(s['exp_avg_sq']).all()) and bool((s['exp_avg_sq']>=0).all())
assert sha(fp)=='34c2bbcb18cdcaedbba634b511240ca02860bb36c59f901567e6ecf485ec255c' and sha(ip)=='c6bbdb5accdc3f33daead250fe75ab5ba7687a6e01b30ba9e95a17895e82ad90' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_OPTIMIZER_PASS',checkpoint_sha256='34c2bbcb18cdcaedbba634b511240ca02860bb36c59f901567e6ecf485ec255c',initial_sha256='c6bbdb5accdc3f33daead250fe75ab5ba7687a6e01b30ba9e95a17895e82ad90',
 optimizer_steps=steps,optimizer_groups=groups,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
