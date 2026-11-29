import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__random_2_8192.npz', 'bytes': 157857, 'sha256': '77d8bcf36b895a0a6f2f8fd72c78b579556d874ddf38282c0bbc1873cc7ecd55', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__bilateral_8192.npz', 'bytes': 157625, 'sha256': 'c2537671a30afac0ec973db6ad7231e16d17724693dbdb5da5c9a3e514bd22f1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__frontoorbital_8192.npz', 'bytes': 157350, 'sha256': '0e1dbd5c8cd4a16f072a1bfb171128fb1640847cd6de85178c408e83ccceca1f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__parietotemporal_8192.npz', 'bytes': 157711, 'sha256': '425677084064fa7b357abe7022f285c4851f5c5f4bfcd26d260dc2df7cb769a3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__random_1_8192.npz', 'bytes': 157909, 'sha256': '1707481e9f307f436cde79846d15d87924a08f5ef885340afef7cd5b6bbe7a58', 'kind': 'reused'}];out=[]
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
