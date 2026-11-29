import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__random_2_labels.npz', 'bytes': 77273, 'sha256': 'c42f719b84827ef91ca48ba4da5235e207b96d58f2c4f6c7058ce8522eba9004', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__bilateral_labels.npz', 'bytes': 76829, 'sha256': 'd23e12038f8c923d9551f2f265c1570d990bd44b174210bb464c12575878e01d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__frontoorbital_labels.npz', 'bytes': 72976, 'sha256': 'cb7a734a7714a3c3c1ffe2605b25391b64170b300b95af755676433b2b324483', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__parietotemporal_labels.npz', 'bytes': 75155, 'sha256': '4c3011ec06dbd962cb10a046344ba8f8b8b3ad246a02a2570a013001b30dd78e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__random_1_labels.npz', 'bytes': 78121, 'sha256': '96e41700b437a555a2a1041b9a156ea9b28a7697ef8b3a751f35c0eef59d7bac', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__random_2_labels.npz', 'bytes': 77117, 'sha256': '1fc9b2741ce137141e3debfd8b338b8c0c9a955e082fd31c8fba86fcb501865a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__bilateral_labels.npz', 'bytes': 74516, 'sha256': 'bb41499a69c1082e01cfc82f6f5ba3731005b22ce3715aeb85c937ba3601237f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__frontoorbital_labels.npz', 'bytes': 71803, 'sha256': '2d626dc1dd54b3d8b3f36cb127266419c771eaba69618d26aa32cd541d07a82c', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
