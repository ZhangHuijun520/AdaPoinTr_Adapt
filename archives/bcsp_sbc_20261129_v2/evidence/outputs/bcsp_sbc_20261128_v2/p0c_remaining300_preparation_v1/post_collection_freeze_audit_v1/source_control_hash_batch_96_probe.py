import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__random_2_8192.npz', 'bytes': 156823, 'sha256': 'c143c3bdf392a75d48c5c01c4c867d7617e8b007e8dc2f745658a4afebf3682a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__bilateral_8192.npz', 'bytes': 157674, 'sha256': 'd3a304077c5822f5eb6d3257560f0e646748dd49ea4f80d52a0d1eedf8f3dfe9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__frontoorbital_8192.npz', 'bytes': 155461, 'sha256': '5622b6507ad0cb030b1167a10e75b19770e56d62f5460c0c023cddc99302ef01'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__parietotemporal_8192.npz', 'bytes': 156177, 'sha256': 'c90722fb42d2362bd6efa8eb92ed56d7a42a95121230f3a84060eca1a0e13768'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__random_1_8192.npz', 'bytes': 156501, 'sha256': '1e80d57a538ac05215fecf20098700de74d424e9f03bfe56d6238350cc82a76a'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
