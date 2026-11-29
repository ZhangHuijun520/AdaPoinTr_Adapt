import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__094__random_2_8192.npz', 'bytes': 154732, 'sha256': '05e4a09c853a3f2d3f0e955107baffb56737707fb8f8480d072d38a0328d90f4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__bilateral_8192.npz', 'bytes': 156479, 'sha256': '552fd535355690b90003590e0d72e2edd07184dff50d62373eb76111c6284761'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__frontoorbital_8192.npz', 'bytes': 155339, 'sha256': '5a3f7bf51e70a61738cc1f846a9c40548dbb85da76196f6c66ad55cfdac91e5c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__parietotemporal_8192.npz', 'bytes': 155403, 'sha256': 'e45f316a8e2cb6a3bf97aa62ee79b8261c4d030fe42525a74508ad244d38d334'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__random_1_8192.npz', 'bytes': 155902, 'sha256': 'd0b7036b769d89668586c6b50f876953e71a153316b80d4e8ccbbd251cce3c93'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
