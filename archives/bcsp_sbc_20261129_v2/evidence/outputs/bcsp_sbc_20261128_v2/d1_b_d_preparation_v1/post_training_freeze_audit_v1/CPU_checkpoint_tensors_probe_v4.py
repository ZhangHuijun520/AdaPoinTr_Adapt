import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_D_FC780_20261128_v1/SBC_B_D_FC780_execution_request_mt93wz_v1.json');assert sha(p)=='06259d63951544a5548926eddbab0a2010fde6609cd42275f10b9494940c3b93';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','8dc434bee29bd9eb13689cf7adade38cc58e9e90ce3e2fd78432c24f11e7e680');ip=exact('initial-FC-state.pth','2798e7d16345c7bc74089d9d62797a12bbeed319c89393529866448d5ccc8fe1');fp=exact('ckpt-last.pth','abc4c027f4e0208321e12f637fbfa53bfc02e0e8533d95cf40fa5e133bc6409c')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['step']==780 and f['epoch']==19 and f['arm']=='B' and f['request_sha256']=='06259d63951544a5548926eddbab0a2010fde6609cd42275f10b9494940c3b93' and f['counts']==c['counts']
def th(t):return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()
actual={n:th(t) for n,t in f['base_model'].items()};assert actual==c['after']['state'] and f['fingerprint']==c['after']
fc={n:th(t) for n,t in i['FC'].items()};assert len(fc)==4 and sum(t.numel() for t in i['FC'].values())==442976
assert all(v==c['before']['state'][n] for n,v in fc.items()) and i['fingerprint']==c['before']
assert all(actual[n]==v for n,v in c['before']['state'].items() if n not in fc)
changed={n:actual[n]!=v for n,v in fc.items()};assert changed==c['FC_changed'] and any(changed.values())
assert sha(fp)=='abc4c027f4e0208321e12f637fbfa53bfc02e0e8533d95cf40fa5e133bc6409c' and sha(ip)=='2798e7d16345c7bc74089d9d62797a12bbeed319c89393529866448d5ccc8fe1' and not torch.cuda.is_initialized()
print(json.dumps(dict(status='CPU_CHECKPOINT_TENSORS_PASS',checkpoint_sha256='abc4c027f4e0208321e12f637fbfa53bfc02e0e8533d95cf40fa5e133bc6409c',initial_sha256='2798e7d16345c7bc74089d9d62797a12bbeed319c89393529866448d5ccc8fe1',
 state_map_sha256=hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),state_tensors=len(actual),
 FC_changed=changed,initial_FC_hashes=fc,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
