import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__110__random_2_8192.npz', 'bytes': 158146, 'sha256': '216dbe6f7b936d8104498d2747879426a46103496ad2f3fca9084541512a38df'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__111__bilateral_8192.npz', 'bytes': 155935, 'sha256': 'e5eddd4c33bbf51ec3f4c395a344be9e842d22b533a6066d66f6d6e35f74dcd9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__111__frontoorbital_8192.npz', 'bytes': 155454, 'sha256': 'fb28b5f6a7b030ca6478abf209fd0700867c6b120203f23625c2cbe0ef02c475'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__111__parietotemporal_8192.npz', 'bytes': 156560, 'sha256': 'b54975bb4ac345613697eba5bed985966432286b02a34765fdb26193b9afa28d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__111__random_1_8192.npz', 'bytes': 157043, 'sha256': 'b65a8e9470edb02408bc02644af95824dfb20b661439b96042c252d33107b7a0'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
