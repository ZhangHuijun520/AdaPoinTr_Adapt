import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__random_1_8192.npz', 'bytes': 156273, 'sha256': '74a2b1939496995f1ea265f63de2f1fd3d0fd80984f897dcf9e62902617eed92'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__random_2_8192.npz', 'bytes': 157944, 'sha256': '235a2d4da033a0e50cd8597fff5554b1a8a37e5307b9cdf8379b22c9dc225459'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__bilateral_8192.npz', 'bytes': 157387, 'sha256': '44ed13250d0c8bf23b7b46f8a6f0d3e514c597b8b9ed38daca46ecb54d630e3d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__parietotemporal_8192.npz', 'bytes': 157337, 'sha256': 'c519ff2bcfab6a8d0b2fcffe6b3a2a388295848633aeaac2bad832f09c865761'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__random_1_8192.npz', 'bytes': 157770, 'sha256': 'cfef8e6e3e093599e62fcfd2ea328db67414836918c579cbcbe4c25e0a9c6bbe'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
