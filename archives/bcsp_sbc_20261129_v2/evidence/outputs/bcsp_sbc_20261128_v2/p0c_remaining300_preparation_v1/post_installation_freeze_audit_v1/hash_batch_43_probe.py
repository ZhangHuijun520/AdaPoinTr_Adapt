import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__080__random_1_labels.npz', 'bytes': 74655, 'sha256': 'e68ea3550fc346f37fc42112a06fe4fe6d87a9e414f2581f20519aac1a94d98d', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__080__random_2_labels.npz', 'bytes': 76405, 'sha256': 'f40400ef1290d3c488c10a294d401205b27508369e68f6d5596009a709403927', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__081__bilateral_labels.npz', 'bytes': 77189, 'sha256': '2ac1c84d10dcc8ad079bf832bc755d6ef0b5c8dbbf71f8e959234368d8300bef', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__081__frontoorbital_labels.npz', 'bytes': 70299, 'sha256': 'b145fbc5f5570374c56757cb393675a4358e0df5a0466830742b8884f6732953', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__081__parietotemporal_labels.npz', 'bytes': 75828, 'sha256': 'cb94d1af9034b69fd0082bd470acd4a6c52745d9262b5384422ca9e2465b6f3b', 'kind': 'installed'}];out=[]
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
