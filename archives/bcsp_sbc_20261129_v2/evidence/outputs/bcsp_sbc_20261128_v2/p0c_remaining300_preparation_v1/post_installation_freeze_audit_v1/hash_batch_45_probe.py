import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__082__random_1_labels.npz', 'bytes': 72497, 'sha256': '582f2dd84e484c8878160a7f18e96896d8f510bcb6bc1317bf4cc5d26a021462', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__082__random_2_labels.npz', 'bytes': 76465, 'sha256': '9f5118271011dd9eac3f9cef188d66e35f95857da6fcb624fbc9c9e28695da8b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__bilateral_labels.npz', 'bytes': 73260, 'sha256': 'e3d0d75f8d56699b71ee50cd8ef311f2b7aac19b72222f32bfe39d15f114835f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__frontoorbital_labels.npz', 'bytes': 70748, 'sha256': '17c3bd9599cb5aa9a0943dcdf4c848ce3616f98fb2af45e4adf5367e30d5f197', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__parietotemporal_labels.npz', 'bytes': 76321, 'sha256': 'dcdbed034817cbc180fa1783efec4bcd648c39393ccbc7876e493e3f670f3f2a', 'kind': 'installed'}];out=[]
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
