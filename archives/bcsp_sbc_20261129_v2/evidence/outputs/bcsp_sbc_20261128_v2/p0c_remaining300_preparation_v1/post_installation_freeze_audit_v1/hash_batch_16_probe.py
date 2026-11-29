import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__random_1_labels.npz', 'bytes': 78121, 'sha256': '96e41700b437a555a2a1041b9a156ea9b28a7697ef8b3a751f35c0eef59d7bac', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__random_2_labels.npz', 'bytes': 77117, 'sha256': '1fc9b2741ce137141e3debfd8b338b8c0c9a955e082fd31c8fba86fcb501865a', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__bilateral_labels.npz', 'bytes': 74516, 'sha256': 'bb41499a69c1082e01cfc82f6f5ba3731005b22ce3715aeb85c937ba3601237f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__frontoorbital_labels.npz', 'bytes': 71803, 'sha256': '2d626dc1dd54b3d8b3f36cb127266419c771eaba69618d26aa32cd541d07a82c', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__parietotemporal_labels.npz', 'bytes': 77920, 'sha256': '9cd24d8f80fd72a4a0829ab1dfc730610b33a5c3dfad5a3c4851ccf5a6a85bb2', 'kind': 'installed'}];out=[]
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
