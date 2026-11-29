import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__063__random_2_8192.npz', 'bytes': 156980, 'sha256': '1a24901f0f9a8a8719633e8785e61d2f58978479860f84007c59232b676c95c2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__bilateral_8192.npz', 'bytes': 156419, 'sha256': 'bbfb048039a4a60f2e1a7b3c5f8de2a350e4b145b9e166334900768b6b947026'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__frontoorbital_8192.npz', 'bytes': 156379, 'sha256': '296e392373c6098b8801a5184e0c88f69eeb5845fe9e5af3f225bce3e9b9f32b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__parietotemporal_8192.npz', 'bytes': 157399, 'sha256': '97ca73bb315b803df6adb7ba213e509eb6a439c0216de60a6720af895b18416e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__random_1_8192.npz', 'bytes': 156106, 'sha256': 'd6024725da4f86133308f0af62c823da2eefce7a5a454503dcaccb77109a1281'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
