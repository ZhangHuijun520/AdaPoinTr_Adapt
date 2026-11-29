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
def th(t):return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()
actual={n:th(t) for n,t in f['base_model'].items()};assert actual==c['after']['state'] and f['fingerprint']==c['after']
fc={n:th(t) for n,t in i['FC'].items()};assert len(fc)==4 and sum(t.numel() for t in i['FC'].values())==442976
assert all(v==c['before']['state'][n] for n,v in fc.items()) and i['fingerprint']==c['before']
assert all(actual[n]==v for n,v in c['before']['state'].items() if n not in fc)
changed={n:actual[n]!=v for n,v in fc.items()};assert changed==c['FC_changed'] and any(changed.values())
assert sha(fp)=='8c255a2f0c580e80daacef71b500e35f0ab9004b3949bfcfa7308628935330fd' and sha(ip)=='6a5c53c6cba934f7ac8f637e3cdb93f0e04f21896555f50b64968d9989615201' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_TENSORS_PASS',checkpoint_sha256='8c255a2f0c580e80daacef71b500e35f0ab9004b3949bfcfa7308628935330fd',initial_sha256='6a5c53c6cba934f7ac8f637e3cdb93f0e04f21896555f50b64968d9989615201',
 state_map_sha256=hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),state_tensors=len(actual),
 FC_changed=changed,initial_FC_hashes=fc,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
