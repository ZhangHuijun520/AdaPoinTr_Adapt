import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__053__random_1_labels.npz', 'bytes': 76915, 'sha256': '5a3223cb8d4e3766ea07beb9bde1144f13808f315781cb8578998cdcd7c2cc95', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__053__random_2_labels.npz', 'bytes': 74954, 'sha256': '598ebbe2a78af4c40a3606bc07085559876d47b51849a825c292e865b0c199f0', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__bilateral_labels.npz', 'bytes': 77239, 'sha256': 'c177b4435b813ae4e11a332539177008d94980e5500f02364b1f190e36dca3c3', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__frontoorbital_labels.npz', 'bytes': 73828, 'sha256': 'a9e4e0d0f96d47e602b6d97620e00773f2a67fe76295a02abd6b13fa139f0b22', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__parietotemporal_labels.npz', 'bytes': 75529, 'sha256': 'e657977d274935652b5b0cbc532d1bf95d2f2e727b9f8a4aee8560996fcbe9d6', 'kind': 'installed'}];out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
