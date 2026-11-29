import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/SBC_B_C_FC780_execution_request_vtsubp_v1.json');assert sha(p)=='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','7bd763319bb1d6e3462c34d3cfade0a00e2c8ae34898b681a4e2f87d25ba8067');ip=exact('initial-FC-state.pth','5992c7f5dfc4e0a067ee2f717f136090f9f423b68bb257653ea9333af560e749');fp=exact('ckpt-last.pth','b3663e696734b53a35d9bb79365e60769b27c2865dfaeb9cba536fad2ef9618b')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['fold']=='C'
assert f['step']==780 and f['epoch']==19 and f['arm']=='B' and f['request_sha256']=='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d' and f['counts']==c['counts']
def th(t):return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()
actual={n:th(t) for n,t in f['base_model'].items()};assert actual==c['after']['state'] and f['fingerprint']==c['after']
fc={n:th(t) for n,t in i['FC'].items()};assert len(fc)==4 and sum(t.numel() for t in i['FC'].values())==442976
assert all(v==c['before']['state'][n] for n,v in fc.items()) and i['fingerprint']==c['before']
assert all(actual[n]==v for n,v in c['before']['state'].items() if n not in fc)
changed={n:actual[n]!=v for n,v in fc.items()};assert changed==c['FC_changed'] and any(changed.values())
assert sha(fp)=='b3663e696734b53a35d9bb79365e60769b27c2865dfaeb9cba536fad2ef9618b' and sha(ip)=='5992c7f5dfc4e0a067ee2f717f136090f9f423b68bb257653ea9333af560e749' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_TENSORS_PASS',checkpoint_sha256='b3663e696734b53a35d9bb79365e60769b27c2865dfaeb9cba536fad2ef9618b',initial_sha256='5992c7f5dfc4e0a067ee2f717f136090f9f423b68bb257653ea9333af560e749',
 state_map_sha256=hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),state_tensors=len(actual),
 FC_changed=changed,initial_FC_hashes=fc,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
