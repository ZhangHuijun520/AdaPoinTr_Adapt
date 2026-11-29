import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__random_1_labels.npz', 'bytes': 75255, 'sha256': '7e074913ea3342949b6d50c29686ab51b0159ee63a92f906bd701bc364a9e1dc', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__random_2_labels.npz', 'bytes': 77273, 'sha256': 'c42f719b84827ef91ca48ba4da5235e207b96d58f2c4f6c7058ce8522eba9004', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__bilateral_labels.npz', 'bytes': 76829, 'sha256': 'd23e12038f8c923d9551f2f265c1570d990bd44b174210bb464c12575878e01d', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__frontoorbital_labels.npz', 'bytes': 72976, 'sha256': 'cb7a734a7714a3c3c1ffe2605b25391b64170b300b95af755676433b2b324483', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__parietotemporal_labels.npz', 'bytes': 75155, 'sha256': '4c3011ec06dbd962cb10a046344ba8f8b8b3ad246a02a2570a013001b30dd78e', 'kind': 'installed'}];out=[]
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
