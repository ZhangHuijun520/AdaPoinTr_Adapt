import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_D_FC780_20261128_v1/SBC_S_D_FC780_execution_request_mt93wz_v1.json');assert sha(p)=='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','f680b2f45eec7f1008c45fa58d47c8f8f283194cc633f53c774101649fea8df4');ip=exact('initial-FC-state.pth','47fee1610bcbac38ce5e0f91b710b512b0bc1f984213f78008912505307fde53');fp=exact('ckpt-last.pth','4844276d11380f2c82ed0038ce7b07776d68e90864443d9da6c9694f7a77256d')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['step']==780 and f['epoch']==19 and f['arm']=='S' and f['request_sha256']=='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad' and f['counts']==c['counts']
n=i['numpy_RNG'];rng=[i['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),i['torch_CPU_RNG'].numpy()]
rng.extend(t.numpy() for t in i['torch_CUDA_RNG']);rh=hashlib.sha256(pickle.dumps(rng,protocol=4)).hexdigest();assert rh==c['before']['rng']
assert i['request_sha256']=='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad' and i['mother']==q['checkpoint'] and not torch.cuda.is_initialized()
assert sha(fp)=='4844276d11380f2c82ed0038ce7b07776d68e90864443d9da6c9694f7a77256d' and sha(ip)=='47fee1610bcbac38ce5e0f91b710b512b0bc1f984213f78008912505307fde53'
print(json.dumps(dict(status='CPU_CHECKPOINT_INITIAL_RNG_PASS',checkpoint_sha256='4844276d11380f2c82ed0038ce7b07776d68e90864443d9da6c9694f7a77256d',initial_sha256='47fee1610bcbac38ce5e0f91b710b512b0bc1f984213f78008912505307fde53',
 initial_rng_sha256=rh,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
