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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_D_FC780_20261128_v1');p=clean(root/'SBC_H_D_FC780_execution_request_mt93wz_v1.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==407964
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='038a579bf09b1d5d04f4141fb8aad41f10258545afd6d3755664e7f12f682056';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_H_D_FC780_mt93wz_transport_v1.tar.gz', 'bytes': 89294, 'sha256': 'cbe72389a70e093e45cf2eb3c87e337f32ba6fdfb06675edecc1decf5621e4ab'}, {'path': '/home/jovyan/SBC_H_D_FC780_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 107, 'sha256': '59063bcecae4b779e4df72f529d1588ac273404eb797ba5be866c80c6e74f53a'}, {'path': '/home/jovyan/SBC_H_D_FC780_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': 'a59519c39f3b5bd3ce8f96a10ee7df5c96d9383e8b64eedccb2368ef786b8651'}]
print(json.dumps([exact(r) for r in rows]))
