import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__075__random_1_labels.npz', 'bytes': 76891, 'sha256': '8358dd37fbf5002cc00a23a12da332a2b5aa6b825a4acbfd3b8d0646aa678543', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__075__random_2_labels.npz', 'bytes': 76336, 'sha256': '038c85c5fed92d6dca60f2a6f4bdc03f1efc29229b2c0c728ec2c8c2392ed855', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__076__bilateral_labels.npz', 'bytes': 76480, 'sha256': '57128e56534f597db33690a90038e10769616711af4c95c1562bd3d078bb7117', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__076__frontoorbital_labels.npz', 'bytes': 71743, 'sha256': '55823f4f8d75012f026fd1b90134306cc1e51d5ba18f956b696078d46b1b6818', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__076__parietotemporal_labels.npz', 'bytes': 76532, 'sha256': '93271db688c5553aca1849feed2a3423f3d4593af2eacffa6eb49eca23c4d0eb', 'kind': 'installed'}];out=[]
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
