import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json');assert sha(p)=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','61ed1651fa9ebbb3a4c5d9a5d046b9b8837271220b4b73d6ee1240885bb8f0f8');ip=exact('initial-FC-state.pth','a5b64859d44eaa96d4c7bfccc05f8c33994b41895638755a0a842324994251d2');fp=exact('ckpt-last.pth','5bc30af01f60a3c30ada8571732dfe9a44d375930c54125b2556294439de8a61')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['fold']=='C'
assert f['step']==780 and f['epoch']==19 and f['arm']=='R' and f['request_sha256']=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369' and f['counts']==c['counts']
assert i['optimizer']['state']=={} and i['optimizer']['param_groups']==f['optimizer']['param_groups']
groups=f['optimizer']['param_groups'];assert len(groups)==1;g=groups[0]
assert (g['lr'],g['betas'],g['eps'],g['weight_decay'])==(3e-5,(.9,.999),1e-8,.01)
assert len(g['params'])==len(f['optimizer']['state'])==4
steps=[]
for ident,t in zip(g['params'],i['FC'].values()):
 s=f['optimizer']['state'][ident];steps.append(float(s['step']))
 assert steps[-1]==780 and s['exp_avg'].shape==s['exp_avg_sq'].shape==t.shape
 assert bool(torch.isfinite(s['exp_avg']).all()) and bool(torch.isfinite(s['exp_avg_sq']).all()) and bool((s['exp_avg_sq']>=0).all())
assert sha(fp)=='5bc30af01f60a3c30ada8571732dfe9a44d375930c54125b2556294439de8a61' and sha(ip)=='a5b64859d44eaa96d4c7bfccc05f8c33994b41895638755a0a842324994251d2' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_OPTIMIZER_PASS',checkpoint_sha256='5bc30af01f60a3c30ada8571732dfe9a44d375930c54125b2556294439de8a61',initial_sha256='a5b64859d44eaa96d4c7bfccc05f8c33994b41895638755a0a842324994251d2',
 optimizer_steps=steps,optimizer_groups=groups,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
