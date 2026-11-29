import os,socket,sys
assert (socket.gethostname(),os.getuid(),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0',1000,'3.10.20')
import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
def exact(r):
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return dict(r,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode),mtime_ns=s.st_mtime_ns)
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_B_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==412688 and hashlib.sha256(b).hexdigest()=='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_B_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 91289, 'sha256': '8403f3bd348e440e634d63d646753974b9fe9326a68f9d31d181963933695be5'}, {'path': '/home/jovyan/SBC_B_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': '69ca167183ddb6748079878f2ddbdb722825f8e9b3714ad63bf0b9e8d64400ec'}, {'path': '/home/jovyan/SBC_B_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': 'e78d2a2a6d500f0aeb99dac68cce6d775c2818f0fd3f0f0f056fddea515da15f'}]
print(json.dumps([exact(r) for r in rows]))
