import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__random_1_labels.npz', 'bytes': 78523, 'sha256': 'e1dc85cc2be7fe34339695b487dc55a5d4ea2e644a8c5c4e56970676f6cdd4e5', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__random_2_labels.npz', 'bytes': 77416, 'sha256': '8c7f8adc6514cccfd5055d077b4d39a2f9ad848bfc0ce65b57c1f2fa1d5f59b5', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__110__bilateral_labels.npz', 'bytes': 76290, 'sha256': 'ec2fdb2b86f2560db97387dc882906593d2d82196f3b3afddb51ddf1597e8107', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__110__frontoorbital_labels.npz', 'bytes': 72810, 'sha256': '07b39d73db1759287657b4ef94ea5703d5d1aadb2d76a4531eb2b0fa94111fbb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__110__parietotemporal_labels.npz', 'bytes': 75931, 'sha256': 'abd6ff755316845745281fe8761ff8c0d0ed8e536f152293cbfbcd91197d7888', 'kind': 'installed'}];out=[]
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
