import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__random_1_labels.npz', 'bytes': 79177, 'sha256': '7e02074eb2a3615abbeaf4bc2a0e9ac06cd61b3109f43cefe901b610bf958d62', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__random_2_labels.npz', 'bytes': 74737, 'sha256': '95330aff855e942a0d16a128269d4ff1e92c25d0ea6f99984f19d665414faf7d', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__bilateral_labels.npz', 'bytes': 76412, 'sha256': 'bd68315b4af012ff8cdcefd76f6e2924c2a6104ca875fc4cb3f31c0dfe4b84ac', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__frontoorbital_labels.npz', 'bytes': 70760, 'sha256': '0d20b08805df85fcb3b34529562f6f2992b30a07d8476c35914370a7172162d6', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__parietotemporal_labels.npz', 'bytes': 73707, 'sha256': '250584cd6218edc5b418f7031b14194367ac215fcd416dd7679f9e6d91e58ef2', 'kind': 'installed'}];out=[]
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
