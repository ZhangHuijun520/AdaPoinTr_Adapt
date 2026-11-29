import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__random_2_8192.npz', 'bytes': 157525, 'sha256': '524ff50786696d98019044faff5782bf4b1c086edda11602ed709179bb1a11ec', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__bilateral_8192.npz', 'bytes': 157025, 'sha256': '89a5e2b6dff7bb42ffeb20cc51523d25edbd79954ee4c9679ef0e5c21bd7c47c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__frontoorbital_8192.npz', 'bytes': 155305, 'sha256': '5435942536b760e5c2dad90822922ec71aa2e230a951064463c403f080e2a31b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__parietotemporal_8192.npz', 'bytes': 157413, 'sha256': '324b53b392bed0a1eb987a3968b257efd1aa8a517be20289b852cb31de6c3559', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__random_1_8192.npz', 'bytes': 157922, 'sha256': '8441267a0ca6a5582750eecf056f4a4a07fb47846fdeedb3ddfb4a2a91059e17', 'kind': 'reused'}];out=[]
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
