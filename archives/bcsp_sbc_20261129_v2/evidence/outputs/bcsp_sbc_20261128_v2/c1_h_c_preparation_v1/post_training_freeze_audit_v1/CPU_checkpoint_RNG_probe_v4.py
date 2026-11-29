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
n=i['numpy_RNG'];rng=[i['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),i['torch_CPU_RNG'].numpy()]
rng.extend(t.numpy() for t in i['torch_CUDA_RNG']);rh=hashlib.sha256(pickle.dumps(rng,protocol=4)).hexdigest();assert rh==c['before']['rng']
assert i['request_sha256']=='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55' and i['mother']==q['checkpoint'] and not torch.cuda.is_initialized()
assert sha(fp)=='34c2bbcb18cdcaedbba634b511240ca02860bb36c59f901567e6ecf485ec255c' and sha(ip)=='c6bbdb5accdc3f33daead250fe75ab5ba7687a6e01b30ba9e95a17895e82ad90'
print(json.dumps(dict(status='CPU_CHECKPOINT_INITIAL_RNG_PASS',checkpoint_sha256='34c2bbcb18cdcaedbba634b511240ca02860bb36c59f901567e6ecf485ec255c',initial_sha256='c6bbdb5accdc3f33daead250fe75ab5ba7687a6e01b30ba9e95a17895e82ad90',
 initial_rng_sha256=rh,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
