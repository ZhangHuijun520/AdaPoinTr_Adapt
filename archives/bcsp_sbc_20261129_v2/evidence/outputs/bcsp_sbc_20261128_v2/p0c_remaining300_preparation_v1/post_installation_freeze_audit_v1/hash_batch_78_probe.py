import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__random_1_8192.npz', 'bytes': 156273, 'sha256': '74a2b1939496995f1ea265f63de2f1fd3d0fd80984f897dcf9e62902617eed92', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__random_2_8192.npz', 'bytes': 157944, 'sha256': '235a2d4da033a0e50cd8597fff5554b1a8a37e5307b9cdf8379b22c9dc225459', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__bilateral_8192.npz', 'bytes': 157387, 'sha256': '44ed13250d0c8bf23b7b46f8a6f0d3e514c597b8b9ed38daca46ecb54d630e3d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__parietotemporal_8192.npz', 'bytes': 157337, 'sha256': 'c519ff2bcfab6a8d0b2fcffe6b3a2a388295848633aeaac2bad832f09c865761', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__random_1_8192.npz', 'bytes': 157770, 'sha256': 'cfef8e6e3e093599e62fcfd2ea328db67414836918c579cbcbe4c25e0a9c6bbe', 'kind': 'reused'}];out=[]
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
