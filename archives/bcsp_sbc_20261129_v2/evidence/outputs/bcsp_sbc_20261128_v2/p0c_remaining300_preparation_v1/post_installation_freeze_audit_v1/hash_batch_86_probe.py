import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__024__parietotemporal_8192.npz', 'bytes': 157271, 'sha256': '23628bc0b6e7b469961217273e68e0a03da8cbf054b58306d6c02eb037366286', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__024__random_1_8192.npz', 'bytes': 156540, 'sha256': '98386a3451eab8629080a3059c190e30a5df08e84841c387b35e19ed02458459', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__bilateral_8192.npz', 'bytes': 157452, 'sha256': '83abc16cc1fe4a3e3b62ad2e8df98926aad304e39ced75f4494f183204e8e081', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__frontoorbital_8192.npz', 'bytes': 155819, 'sha256': '60d9f24dbd83644072535cf494fb9a0e351eef6e750c1a28cb06bb2a2f24a8c3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__parietotemporal_8192.npz', 'bytes': 155159, 'sha256': 'eafa5221fff3ae751cbbff0708cab31e366878052832d8da43996190b68d84e0', 'kind': 'reused'}];out=[]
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
