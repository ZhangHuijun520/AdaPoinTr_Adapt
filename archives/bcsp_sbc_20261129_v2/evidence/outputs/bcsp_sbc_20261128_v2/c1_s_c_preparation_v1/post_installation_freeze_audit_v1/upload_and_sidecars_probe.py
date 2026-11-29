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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_S_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==416742 and hashlib.sha256(b).hexdigest()=='8e226e23583bfbe7272cd4a8676de9efccea0717e5154b968dc9ffecf5e3ad4a';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 92554, 'sha256': 'edd6c84db4ea589feb16084ceba56a7abb6ac47e718fff70e87a1576067b1f85'}, {'path': '/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': '606127d1924cd1f7545e190afa980b9055b3420b2c1476cafab75d2b62071933'}, {'path': '/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': 'ede471914c7b4aafe0a5095ca02d8f058283a3190bbd3932613e01b9aafa1e2b'}]
print(json.dumps([exact(r) for r in rows]))
