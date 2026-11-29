import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__078__random_2_8192.npz', 'bytes': 157272, 'sha256': '2e12132d4b8b26339b85c184c6c1066af72a482d880eeb551f6a1ea30f1354af', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__080__bilateral_8192.npz', 'bytes': 155478, 'sha256': 'faab08e6225cd75e514de126bb8c663fada828bb3057112b910e665131b1fe4d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__080__frontoorbital_8192.npz', 'bytes': 156083, 'sha256': 'd191ff0eae7adf75d9f1cfd48cf2489b7fd17610409e0749c908eed5793847c9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__080__parietotemporal_8192.npz', 'bytes': 157683, 'sha256': '4d77a0a781c59b40434f3c01a3a2fdfaf7b0bc616d31172e1ff5ce31189561f5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__080__random_1_8192.npz', 'bytes': 155437, 'sha256': 'df2a6ad75f9eeabd0b338e4ca86a607248018921221f3f03f00cca4e283e26b1', 'kind': 'reused'}];out=[]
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
