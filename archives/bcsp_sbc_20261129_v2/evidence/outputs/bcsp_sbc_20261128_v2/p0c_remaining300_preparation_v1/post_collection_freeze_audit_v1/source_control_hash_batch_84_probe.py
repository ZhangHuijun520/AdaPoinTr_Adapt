import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__bilateral_8192.npz', 'bytes': 157896, 'sha256': 'ce6966cdd6e18f2fdf46e76acabba4ef3f5a51a3ca5e8da546d9ef075a6ac629'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__frontoorbital_8192.npz', 'bytes': 156821, 'sha256': 'c33703a60b5a46d1c089504c0ccf6202dbb34dc2785b12162a49ef6083e434cf'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__parietotemporal_8192.npz', 'bytes': 156859, 'sha256': '094eebc0263a4d118ee5c1180f0ec823ea66d97b6e9e7064f1e718c3ad8fb388'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__random_2_8192.npz', 'bytes': 158191, 'sha256': '96cbab5e9501b61cf67acbfe2e7989673fa4a696769e602aea57a36fbf4ed62a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__bilateral_8192.npz', 'bytes': 158379, 'sha256': '9ff79fdc1b33537229f46a70426e37f21a92f3875b64cd58fead4fc6c82713a5'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
