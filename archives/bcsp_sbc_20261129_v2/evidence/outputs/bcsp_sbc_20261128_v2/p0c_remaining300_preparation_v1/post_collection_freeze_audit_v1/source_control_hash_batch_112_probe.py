import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__random_2_8192.npz', 'bytes': 158068, 'sha256': 'e02966d055a9523065a1bf04baa5106d1950985982c4843e9261727524c02e2f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__bilateral_8192.npz', 'bytes': 155859, 'sha256': '4fe4dd599127ed8217880e4f97ea8b50799af9829de39854ce46fdc91c077ec4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__frontoorbital_8192.npz', 'bytes': 154005, 'sha256': 'e80f9d4908757619ccc4057e622dfbaaed57c3f1b0b7498707f7f63e5b9ece43'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__parietotemporal_8192.npz', 'bytes': 157681, 'sha256': '205d462c5b3e411d85a3deb3eee6b7afdfda2cca9d54d3beeb611fe2c9e15f1a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__random_1_8192.npz', 'bytes': 158074, 'sha256': '9307988a66b211d02aabb076b2e125b91dc90e93e908011db533a4f1fc3f2d67'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
