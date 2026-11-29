import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__000__random_1_labels.npz', 'bytes': 74420, 'sha256': 'b84caee220991ee83f3bd17b372ba447876ad067eff1db69605a04e200a7c9a4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__000__random_2_labels.npz', 'bytes': 78527, 'sha256': 'c1f3ae3de779bd3b11c58f9fa19136a2d7584201113f8840e65c21089c279528', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__001__frontoorbital_labels.npz', 'bytes': 72138, 'sha256': 'fb6d0530810315b889907c8b690193d5e555eb207d7ec737004e07d04be770c5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__001__parietotemporal_labels.npz', 'bytes': 74087, 'sha256': '121cc62ae49e4fe28a6ee8c2acf6f34dbd398e5755cf4c8560e887232cef2d27', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__001__random_1_labels.npz', 'bytes': 76564, 'sha256': '4a49fe6ad974f3cfe10e7138c8af968992dc8130144e0d1bafb43914cf7deecb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__001__random_2_labels.npz', 'bytes': 76437, 'sha256': '94fe0d18552c3b929493d4a70142506fe5998867995f17adf76b2c9f112b4ae9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__002__frontoorbital_labels.npz', 'bytes': 71775, 'sha256': 'f92443fa696a7c153bea625c0106e695ebeb92113687c3b50dd426324042e4e1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__002__parietotemporal_labels.npz', 'bytes': 75433, 'sha256': 'f23ae6bd25a11605bbb5819a1e848283cdbbf16baa19eb0d97533b3ca304d95d', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
