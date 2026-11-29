import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_native525_20261129_v1');p=clean(root/'SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==68038
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='a5ab68cf24717d981ccd411273f31ee47ada448632cbf4c9774398088d8a67c4';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_NRHBS_C_native525_vtsubp_transport_v1.tar.gz', 'bytes': 42269, 'sha256': '39e6f42e385767d12fbd98da50a92606130d766f03c7c1b7b358e6ed4f2209b3'}, {'path': '/home/jovyan/SBC_NRHBS_C_native525_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 115, 'sha256': '4fab1383728ef80f3cca8c8a01e4a4bb02207beb18812103ac0153c4dd0b3fc9'}, {'path': '/home/jovyan/SBC_NRHBS_C_native525_vtsubp_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': 'af23eb303a635b3410580ab26715aafc6f9bca382a05cfc656f8896e89e2da26'}]
print(json.dumps([exact(r) for r in rows]))
