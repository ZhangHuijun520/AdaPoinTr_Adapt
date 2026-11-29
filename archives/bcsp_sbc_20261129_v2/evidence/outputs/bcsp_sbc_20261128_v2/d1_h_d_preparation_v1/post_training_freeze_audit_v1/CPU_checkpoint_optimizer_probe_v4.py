import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_D_FC780_20261128_v1/SBC_H_D_FC780_execution_request_mt93wz_v1.json');assert sha(p)=='038a579bf09b1d5d04f4141fb8aad41f10258545afd6d3755664e7f12f682056';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','ba0f28b55cc5f3a2488d20835651b3e9db4678b12192da431e0b97b0681af2ad');ip=exact('initial-FC-state.pth','6a5c53c6cba934f7ac8f637e3cdb93f0e04f21896555f50b64968d9989615201');fp=exact('ckpt-last.pth','8c255a2f0c580e80daacef71b500e35f0ab9004b3949bfcfa7308628935330fd')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['step']==780 and f['epoch']==19 and f['arm']=='H' and f['request_sha256']=='038a579bf09b1d5d04f4141fb8aad41f10258545afd6d3755664e7f12f682056' and f['counts']==c['counts']
assert i['optimizer']['state']=={} and i['optimizer']['param_groups']==f['optimizer']['param_groups']
groups=f['optimizer']['param_groups'];assert len(groups)==1;g=groups[0]
assert (g['lr'],g['betas'],g['eps'],g['weight_decay'])==(3e-5,(.9,.999),1e-8,.01)
assert len(g['params'])==len(f['optimizer']['state'])==4
steps=[]
for ident,t in zip(g['params'],i['FC'].values()):
 s=f['optimizer']['state'][ident];steps.append(float(s['step']))
 assert steps[-1]==780 and s['exp_avg'].shape==s['exp_avg_sq'].shape==t.shape
 assert bool(torch.isfinite(s['exp_avg']).all()) and bool(torch.isfinite(s['exp_avg_sq']).all()) and bool((s['exp_avg_sq']>=0).all())
assert sha(fp)=='8c255a2f0c580e80daacef71b500e35f0ab9004b3949bfcfa7308628935330fd' and sha(ip)=='6a5c53c6cba934f7ac8f637e3cdb93f0e04f21896555f50b64968d9989615201' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_OPTIMIZER_PASS',checkpoint_sha256='8c255a2f0c580e80daacef71b500e35f0ab9004b3949bfcfa7308628935330fd',initial_sha256='6a5c53c6cba934f7ac8f637e3cdb93f0e04f21896555f50b64968d9989615201',
 optimizer_steps=steps,optimizer_groups=groups,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
