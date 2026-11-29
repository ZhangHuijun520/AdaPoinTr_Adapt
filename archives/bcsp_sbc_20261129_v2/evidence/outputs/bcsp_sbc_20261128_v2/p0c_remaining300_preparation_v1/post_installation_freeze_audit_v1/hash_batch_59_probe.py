import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__random_1_labels.npz', 'bytes': 77441, 'sha256': 'c1d37f541366e71e21bffaccd030da33ceeb1d8f57dc9ca9c950bebc2d56973f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__random_2_labels.npz', 'bytes': 76594, 'sha256': '8a0453882427a1b36cfa9d5f6d0eb816bf85546ab4fb6a705cb4c47400ec8448', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__113__bilateral_labels.npz', 'bytes': 79015, 'sha256': 'd0bb50a3e06623d9cb9f79b9689409bb746e07f192ff2bf50d1a68702c627c57', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__113__frontoorbital_labels.npz', 'bytes': 72275, 'sha256': '3b3be9f3077c8352acd0c15bb7d5d5e1f30fd7c86709274fa71491c3e1da9dc3', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__113__parietotemporal_labels.npz', 'bytes': 76687, 'sha256': '4c8b5e67514041e696e332a3cc425fc00d51b0684da703440e037dc77921a045', 'kind': 'installed'}];out=[]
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
