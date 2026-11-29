import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__091__random_1_labels.npz', 'bytes': 74407, 'sha256': '3ee04606b527192ebb2f2ecfbc8097f882d34f6061caaef907201ca087544ad6', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__091__random_2_labels.npz', 'bytes': 71684, 'sha256': 'f4ccd5c4f97daa787a4911875ded8f25870538b81284240ca10810b7975faf21', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__092__bilateral_labels.npz', 'bytes': 78883, 'sha256': '3be9470df5aeeaa5f99ab0411f2cc5c136f93e4e6a8bd5eeb8689512f89ecd02', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__092__frontoorbital_labels.npz', 'bytes': 71841, 'sha256': '8fa7dec292436c66af81dadc04db2c64beba3c73eb91adc8c2a5539495cdbf54', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__092__parietotemporal_labels.npz', 'bytes': 75918, 'sha256': '8c4721866d42c04a208bbe5d339cf8975a84877244ead3e5104ba1e667def47d', 'kind': 'installed'}];out=[]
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
