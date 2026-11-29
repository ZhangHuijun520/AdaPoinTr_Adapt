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
n=i['numpy_RNG'];rng=[i['python_RNG'],(n['algorithm'],np.array(n['keys'],dtype=np.uint32),n['position'],n['has_gauss'],n['cached_gaussian']),i['torch_CPU_RNG'].numpy()]
rng.extend(t.numpy() for t in i['torch_CUDA_RNG']);rh=hashlib.sha256(pickle.dumps(rng,protocol=4)).hexdigest();assert rh==c['before']['rng']
assert i['request_sha256']=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369' and i['mother']==q['checkpoint'] and not torch.cuda.is_initialized()
assert sha(fp)=='5bc30af01f60a3c30ada8571732dfe9a44d375930c54125b2556294439de8a61' and sha(ip)=='a5b64859d44eaa96d4c7bfccc05f8c33994b41895638755a0a842324994251d2'
print(json.dumps(dict(status='CPU_CHECKPOINT_INITIAL_RNG_PASS',checkpoint_sha256='5bc30af01f60a3c30ada8571732dfe9a44d375930c54125b2556294439de8a61',initial_sha256='a5b64859d44eaa96d4c7bfccc05f8c33994b41895638755a0a842324994251d2',
 initial_rng_sha256=rh,CUDA_initialized=False,model_forward=0,parameter_updates=0)))
