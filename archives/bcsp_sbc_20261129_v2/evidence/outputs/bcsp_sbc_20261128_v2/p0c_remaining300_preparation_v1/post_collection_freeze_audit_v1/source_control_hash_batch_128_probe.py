import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__102__random_2_8192.npz', 'bytes': 157709, 'sha256': '85014e0f9af8c10aa5ffac4847bb64c4bc88012bc3a2ea24a5ff8982fa71912f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__bilateral_8192.npz', 'bytes': 157420, 'sha256': '179ae975d4a663e5bc8c1f751ccdb2ba6f8da6ba23f0ce92c689257f9fec2a13'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__frontoorbital_8192.npz', 'bytes': 155050, 'sha256': 'e3ce8ccb699e6f054830d8c99a06807532c6ba4cba198c228ca4a95c9171cdc7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__parietotemporal_8192.npz', 'bytes': 156400, 'sha256': 'fc4dc750e11c9d156cfac4d54399200655cba6485833faedb3796134570ca7c5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__random_1_8192.npz', 'bytes': 156095, 'sha256': 'd107cdaee2ed06f7f9dece3260f5295319af2226e324d91792a1c151463df653'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
