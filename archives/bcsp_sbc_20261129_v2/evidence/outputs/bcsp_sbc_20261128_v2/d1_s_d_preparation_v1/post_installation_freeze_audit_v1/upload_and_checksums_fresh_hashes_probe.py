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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_D_FC780_20261128_v1');p=clean(root/'SBC_S_D_FC780_execution_request_mt93wz_v1.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==416200
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_S_D_FC780_mt93wz_transport_v1.tar.gz', 'bytes': 91901, 'sha256': '3db268d494f124a4b83afefea4530668ac03d5ba86a77ed23a71414f0c549d19'}, {'path': '/home/jovyan/SBC_S_D_FC780_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 107, 'sha256': '42598edac15c224dea8c577983aa937cefd163df32a0323521e8b9233c3df158'}, {'path': '/home/jovyan/SBC_S_D_FC780_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': '608fb2c6815ce2289746bc7c474aa4ccd047a0d128f619164a05fa9ab038d906'}]
print(json.dumps([exact(r) for r in rows]))
