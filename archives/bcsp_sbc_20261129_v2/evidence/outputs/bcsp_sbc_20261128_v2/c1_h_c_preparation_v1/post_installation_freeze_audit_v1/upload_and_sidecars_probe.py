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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_H_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==408849 and hashlib.sha256(b).hexdigest()=='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_H_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 90053, 'sha256': '47bd36505d4e37ee25e4aba0510bd5d4157dc4d5647f1931d8fcce9acf7c7f54'}, {'path': '/home/jovyan/SBC_H_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': '4522328180f5b87d75f136f90a0acc79eff5370d1b483c2af6a092acf574fa3a'}, {'path': '/home/jovyan/SBC_H_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': 'ff3a45b275acd4b798cf3fe6d621fa0c7937d777367a89579f48ac13fc26a653'}]
print(json.dumps([exact(r) for r in rows]))
