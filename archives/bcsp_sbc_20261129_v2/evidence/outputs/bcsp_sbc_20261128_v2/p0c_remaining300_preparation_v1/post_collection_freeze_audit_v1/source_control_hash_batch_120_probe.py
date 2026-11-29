import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__random_2_8192.npz', 'bytes': 157525, 'sha256': '524ff50786696d98019044faff5782bf4b1c086edda11602ed709179bb1a11ec'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__bilateral_8192.npz', 'bytes': 157025, 'sha256': '89a5e2b6dff7bb42ffeb20cc51523d25edbd79954ee4c9679ef0e5c21bd7c47c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__frontoorbital_8192.npz', 'bytes': 155305, 'sha256': '5435942536b760e5c2dad90822922ec71aa2e230a951064463c403f080e2a31b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__parietotemporal_8192.npz', 'bytes': 157413, 'sha256': '324b53b392bed0a1eb987a3968b257efd1aa8a517be20289b852cb31de6c3559'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__random_1_8192.npz', 'bytes': 157922, 'sha256': '8441267a0ca6a5582750eecf056f4a4a07fb47846fdeedb3ddfb4a2a91059e17'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
