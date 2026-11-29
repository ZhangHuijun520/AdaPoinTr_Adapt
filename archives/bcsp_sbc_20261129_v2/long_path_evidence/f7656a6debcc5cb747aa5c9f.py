import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__random_1_8192.npz', 'bytes': 158045, 'sha256': '82e1271d6b85a185966b3a787efa849f7d708398c3cbad9faa8cdd1c5c453919'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__random_1_8192.npz', 'bytes': 155718, 'sha256': 'a597b2ad768d701b123c13b5ff2b79a28532a08b566c64843b0626d033e1ee4c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__random_1_8192.npz', 'bytes': 157644, 'sha256': 'f90c5b1c146e7c335a1fc84159a7df6dc479f5d43d0e6b8f24751750e2c5eb37'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__random_2_8192.npz', 'bytes': 158413, 'sha256': '98f9aa6669b69123dd3440125bc625e35115b0bab820188700c37733c41f2787'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__024__random_2_8192.npz', 'bytes': 157781, 'sha256': '34c820b91e30226f8231eac8529f1079660c16e9e1dcba5273b7bb4c6c3a0b54'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
