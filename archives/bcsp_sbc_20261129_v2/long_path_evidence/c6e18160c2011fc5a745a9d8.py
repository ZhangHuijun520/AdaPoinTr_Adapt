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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_deployment128_20261129_v1');p=clean(root/'SBC_NS_deployment128_execution_request_vtsubp_v1.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==43208
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_NS_deployment128_vtsubp_transport_v1.tar.gz', 'bytes': 19948, 'sha256': '9b1997018d969a5564614ffd65f39115f20bd148617b0999d1aa509b9cfdf8c7'}, {'path': '/home/jovyan/SBC_NS_deployment128_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 115, 'sha256': 'a35ae5ffe8ffd3a3d9b630b4477841aa9f6b4f0eef9be7e3d559c3ddeb1758e9'}, {'path': '/home/jovyan/SBC_NS_deployment128_vtsubp_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': '8f95608612910b89c9913154342cd976363be62af3d9f34cd7a74dbc916b9e5e'}]
print(json.dumps([exact(r) for r in rows]))
