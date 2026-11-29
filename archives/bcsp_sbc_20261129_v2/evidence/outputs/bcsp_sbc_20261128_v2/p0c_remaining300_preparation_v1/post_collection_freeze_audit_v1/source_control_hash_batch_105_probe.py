import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__random_2_8192.npz', 'bytes': 157857, 'sha256': '77d8bcf36b895a0a6f2f8fd72c78b579556d874ddf38282c0bbc1873cc7ecd55'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__bilateral_8192.npz', 'bytes': 157625, 'sha256': 'c2537671a30afac0ec973db6ad7231e16d17724693dbdb5da5c9a3e514bd22f1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__frontoorbital_8192.npz', 'bytes': 157350, 'sha256': '0e1dbd5c8cd4a16f072a1bfb171128fb1640847cd6de85178c408e83ccceca1f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__parietotemporal_8192.npz', 'bytes': 157711, 'sha256': '425677084064fa7b357abe7022f285c4851f5c5f4bfcd26d260dc2df7cb769a3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__random_1_8192.npz', 'bytes': 157909, 'sha256': '1707481e9f307f436cde79846d15d87924a08f5ef885340afef7cd5b6bbe7a58'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
