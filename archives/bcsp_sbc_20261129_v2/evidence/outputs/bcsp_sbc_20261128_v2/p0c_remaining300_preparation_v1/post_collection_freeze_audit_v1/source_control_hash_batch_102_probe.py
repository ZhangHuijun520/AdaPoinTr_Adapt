import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__053__random_2_8192.npz', 'bytes': 156982, 'sha256': '825c27f1406a725321897da8d817e0218172fe580c86a201fbef26868b3fadab'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__bilateral_8192.npz', 'bytes': 156516, 'sha256': 'e80f2a1844f3290ad570d5f0828a803fd0454f7299d391747e83385595723e1a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__frontoorbital_8192.npz', 'bytes': 155120, 'sha256': '159890a7688fc7788887b5c9ba86473363461bf19f15589754a929aba77a6f47'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__parietotemporal_8192.npz', 'bytes': 156123, 'sha256': 'ae731c20b0f18c05e534438e0e1f51cc60f142f0cc3fa1d0e2fa3db483e490df'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__random_1_8192.npz', 'bytes': 158374, 'sha256': '8178acb0962f8c35c0064816b75c224f51566647445597b99a9f903e3aad83c0'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
