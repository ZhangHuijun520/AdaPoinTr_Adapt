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
n=i['numpy_RNG'];rng=[i['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),i['torch_CPU_RNG'].numpy()]
rng.extend(t.numpy() for t in i['torch_CUDA_RNG']);rh=hashlib.sha256(pickle.dumps(rng,protocol=4)).hexdigest();assert rh==c['before']['rng']
assert i['request_sha256']=='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d' and i['mother']==q['checkpoint'] and not torch.cuda.is_initialized()
assert sha(fp)=='b3663e696734b53a35d9bb79365e60769b27c2865dfaeb9cba536fad2ef9618b' and sha(ip)=='5992c7f5dfc4e0a067ee2f717f136090f9f423b68bb257653ea9333af560e749'
print(json.dumps(dict(status='CPU_CHECKPOINT_INITIAL_RNG_PASS',checkpoint_sha256='b3663e696734b53a35d9bb79365e60769b27c2865dfaeb9cba536fad2ef9618b',initial_sha256='5992c7f5dfc4e0a067ee2f717f136090f9f423b68bb257653ea9333af560e749',
 initial_rng_sha256=rh,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
