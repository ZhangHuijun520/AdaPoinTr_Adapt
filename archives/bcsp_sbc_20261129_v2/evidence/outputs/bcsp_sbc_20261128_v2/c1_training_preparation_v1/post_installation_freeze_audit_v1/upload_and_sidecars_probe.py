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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_R_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==403286 and hashlib.sha256(b).hexdigest()=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_R_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 331529, 'sha256': '1945ed491faf37dc14ddc27f9aa6b9aa30a0f5a918edf0527edd4e22d6e11270'}, {'path': '/home/jovyan/SBC_R_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': 'c90f5350eb088003b62e2c87d69c1be10ea9c309a5e3f8c405fafb1c78f9565b'}, {'path': '/home/jovyan/SBC_R_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 8, 'sha256': '088f27dd3e028c5a5e30bf61fa9d46e1820f0b6d414460635c62607f5f72fab6'}]
print(json.dumps([exact(r) for r in rows]))
