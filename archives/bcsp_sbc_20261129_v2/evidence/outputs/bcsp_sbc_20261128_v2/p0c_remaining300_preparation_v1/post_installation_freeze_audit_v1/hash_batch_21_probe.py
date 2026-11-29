import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__random_1_labels.npz', 'bytes': 76671, 'sha256': '02dda81000529eb737ebf63992e4e4143e9c5951e85fdd6848fa7a753f944b49', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__random_2_labels.npz', 'bytes': 77077, 'sha256': '22b4080ebc0038e1fa340bf3ab77f8873d10bd9285f3ee19ef7de1dd92c48206', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__bilateral_labels.npz', 'bytes': 77725, 'sha256': '3d14fb85c3265ec1e8407bbf1c7f26d90d0f37c2c21a577005b0870855b09cee', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__frontoorbital_labels.npz', 'bytes': 70580, 'sha256': 'd3055222a889d7e682b88b1db5d627e7ffbd308731ea5954e8fc575f5fab44c3', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__parietotemporal_labels.npz', 'bytes': 73032, 'sha256': 'e6c0058bf22b24d9e56d291f047b00c22df6516e29b7f1005eb6d0f852089b16', 'kind': 'installed'}];out=[]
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
