import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__random_1_labels.npz', 'bytes': 78994, 'sha256': '343441b97eff23e086c82a449f5f02966efac595b49082bb7bf61d8d6e7d4c59', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__random_2_labels.npz', 'bytes': 76518, 'sha256': 'dfb04c5b66313c9e9defedb500106795466cd609522cb2f1665f008fbde4c6ea', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__bilateral_labels.npz', 'bytes': 78063, 'sha256': '178d4ad06c0eed20a50c1ee1eb65750939777c3d5ea372e995bee242440e9388', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__frontoorbital_labels.npz', 'bytes': 73243, 'sha256': '55b3b5e7cf3bcd1a1e6a5fadef8a3342f44f27f277d35133f863dfe69e5abacb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__parietotemporal_labels.npz', 'bytes': 72626, 'sha256': '59b55bbb597233cbd4032d08a67f7be22f11c7697ff039be0428eeff2019f7e0', 'kind': 'installed'}];out=[]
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
