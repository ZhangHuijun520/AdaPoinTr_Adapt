import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_D_FC780_20261128_v1');p=clean(root/'SBC_B_D_FC780_execution_request_mt93wz_v1.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==411796
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='06259d63951544a5548926eddbab0a2010fde6609cd42275f10b9494940c3b93';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_B_D_FC780_mt93wz_transport_v1.tar.gz', 'bytes': 90629, 'sha256': '58b8aabd4d0f588ab74eedc5203649ca7c2c129e35e1cda478432d3f5a890b0b'}, {'path': '/home/jovyan/SBC_B_D_FC780_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 107, 'sha256': 'ff58256066238c7e16185f4a724145c3894baf6ad0dad73451ce389ea89ad02d'}, {'path': '/home/jovyan/SBC_B_D_FC780_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': '10ae81b6d0b454790ae6878a7e5a24f82d69f76dacff8645fa62dfefca695f0f'}]
print(json.dumps([exact(r) for r in rows]))
