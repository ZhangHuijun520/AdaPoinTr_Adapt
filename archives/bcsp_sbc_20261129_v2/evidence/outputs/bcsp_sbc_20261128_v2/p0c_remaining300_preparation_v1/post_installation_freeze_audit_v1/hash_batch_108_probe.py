import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__063__random_2_8192.npz', 'bytes': 156980, 'sha256': '1a24901f0f9a8a8719633e8785e61d2f58978479860f84007c59232b676c95c2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__bilateral_8192.npz', 'bytes': 156419, 'sha256': 'bbfb048039a4a60f2e1a7b3c5f8de2a350e4b145b9e166334900768b6b947026', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__frontoorbital_8192.npz', 'bytes': 156379, 'sha256': '296e392373c6098b8801a5184e0c88f69eeb5845fe9e5af3f225bce3e9b9f32b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__parietotemporal_8192.npz', 'bytes': 157399, 'sha256': '97ca73bb315b803df6adb7ba213e509eb6a439c0216de60a6720af895b18416e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__random_1_8192.npz', 'bytes': 156106, 'sha256': 'd6024725da4f86133308f0af62c823da2eefce7a5a454503dcaccb77109a1281', 'kind': 'reused'}];out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
