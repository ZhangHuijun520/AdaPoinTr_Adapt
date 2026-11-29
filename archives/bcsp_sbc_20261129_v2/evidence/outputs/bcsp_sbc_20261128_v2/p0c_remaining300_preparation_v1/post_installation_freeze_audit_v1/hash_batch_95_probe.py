import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__039__random_2_8192.npz', 'bytes': 158059, 'sha256': 'a53c32087b52fe7865fba86a855872cd02f569a385596841b97d558d4a67d697', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__bilateral_8192.npz', 'bytes': 157853, 'sha256': '4eaffa67f409222cb1b4492d20de71e081b8fc469e8b575474bad2e796797123', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__frontoorbital_8192.npz', 'bytes': 156857, 'sha256': '62fc94e78a0e23442979019071416be70f27a22cfde8ee94bde72ff80af5230c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__parietotemporal_8192.npz', 'bytes': 157631, 'sha256': '6e075945150a0636eb155766452a33ac28e60122242de19d742ef74a250473f2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__random_1_8192.npz', 'bytes': 157670, 'sha256': 'e791d6ddbaa6aaec2b86f00cdddc89d4e8e7407d9ebe1a064a54ef87d023a175', 'kind': 'reused'}];out=[]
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
