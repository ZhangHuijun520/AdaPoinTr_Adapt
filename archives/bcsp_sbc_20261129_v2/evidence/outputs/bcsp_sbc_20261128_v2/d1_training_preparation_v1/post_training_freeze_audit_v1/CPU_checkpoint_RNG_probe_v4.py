import os,socket,sys,json,hashlib,pickle
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
os.environ['CUDA_VISIBLE_DEVICES']='-1'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/SBC_R_D_FC780_execution_request_mt93wz_v1.json');assert sha(p)=='8c4e9a17c9d0458bf8c781f84615dc9f0e9f5d959d430ad6e2838e12bf695dff';q=json.loads(p.read_bytes());root=Path(q['output'])
def exact(name,h):
 p=root/name;assert not any(x.is_symlink() for x in (p,*p.parents)) and sha(p)==h
 return p
cp=exact('completion.json','c9ad97321faf1054f6573fe59ac530c83f1f38093a3ed9a7d1423acd332275e4');ip=exact('initial-FC-state.pth','d631ca4f29ba23191797f3cedb2c6bf0dc39beaa1215f7e039de9267950482a3');fp=exact('ckpt-last.pth','47ed7241ba5e4b89ab241fdaad4fd5142eb0a7da5abc0ad746484d63fb00fbb9')
c=json.loads(cp.read_bytes());sys.path.insert(0,q['parent']['site_packages'])
import torch,numpy as np
torch.set_num_threads(2);assert not torch.cuda.is_initialized()
i=torch.load(ip,map_location='cpu',weights_only=True);f=torch.load(fp,map_location='cpu',weights_only=True)
assert f['step']==780 and f['epoch']==19 and f['arm']=='R' and f['request_sha256']=='8c4e9a17c9d0458bf8c781f84615dc9f0e9f5d959d430ad6e2838e12bf695dff' and f['counts']==c['counts']
n=i['numpy_RNG'];rng=[i['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),i['torch_CPU_RNG'].numpy()]
rng.extend(t.numpy() for t in i['torch_CUDA_RNG']);rh=hashlib.sha256(pickle.dumps(rng,protocol=4)).hexdigest();assert rh==c['before']['rng']
assert i['request_sha256']=='8c4e9a17c9d0458bf8c781f84615dc9f0e9f5d959d430ad6e2838e12bf695dff' and i['mother']==q['checkpoint'] and not torch.cuda.is_initialized()
assert sha(fp)=='47ed7241ba5e4b89ab241fdaad4fd5142eb0a7da5abc0ad746484d63fb00fbb9' and sha(ip)=='d631ca4f29ba23191797f3cedb2c6bf0dc39beaa1215f7e039de9267950482a3'
print(json.dumps(dict(status='CPU_CHECKPOINT_INITIAL_RNG_PASS',checkpoint_sha256='47ed7241ba5e4b89ab241fdaad4fd5142eb0a7da5abc0ad746484d63fb00fbb9',initial_sha256='d631ca4f29ba23191797f3cedb2c6bf0dc39beaa1215f7e039de9267950482a3',
 initial_rng_sha256=rh,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
