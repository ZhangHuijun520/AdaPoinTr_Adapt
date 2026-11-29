import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/oasg_p2_worker_v1.py', 'bytes': 13035, 'sha256': '1622238a71861c842617733c9d5e1c47a1bb22b02491f0e0a48369997d651dfb'}]
for r in rows:
 p=Path(r['path']);assert p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents)) and p.is_file()
 a=p.stat();h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 b=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns)
 assert b.st_size==r['bytes'] and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=rows)))
