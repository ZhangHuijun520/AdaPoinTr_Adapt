import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__072__random_1_labels.npz', 'bytes': 73037, 'sha256': '5f5562b45c3c6cba7371419185c5f2a9c96f75911b1f6a531554d3e626fccb3b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__072__random_2_labels.npz', 'bytes': 77547, 'sha256': 'e56bd137d8412b88c482c07581f407c2b1ae643f0f839a3721b8e80315fd534e', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__bilateral_labels.npz', 'bytes': 76191, 'sha256': 'c806948233811a05a74c51680f373e5ee03398e919c73b77d9d08ec0828b813f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__frontoorbital_labels.npz', 'bytes': 72414, 'sha256': '6120ed4b656650bf5992791403fb9402da4b70053de38fd960d2780fea38ae98', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__parietotemporal_labels.npz', 'bytes': 75371, 'sha256': '0f90b606f008bd4a5eae527ae25d9a00f909186b0be1990bf3c144eea479cd9d', 'kind': 'installed'}];out=[]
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
