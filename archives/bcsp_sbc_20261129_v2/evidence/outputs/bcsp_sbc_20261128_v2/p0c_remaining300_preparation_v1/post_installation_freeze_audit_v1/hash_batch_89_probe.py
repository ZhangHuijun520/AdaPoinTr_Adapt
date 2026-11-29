import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__028__random_2_8192.npz', 'bytes': 157454, 'sha256': 'dbce9443e78471280c7357d1359b4d38f9c4f0415723fdb78b5ecd374250c874', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__bilateral_8192.npz', 'bytes': 158151, 'sha256': '0172aed7b4fd2ae5fc34792f83bf089ab9cd5a789dedb0b364da384c368eb222', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__frontoorbital_8192.npz', 'bytes': 156010, 'sha256': '09fafa76c51d9abe1713f46da117f56dd610a6f44f56b84a1aa98a2b1f3f6c83', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__parietotemporal_8192.npz', 'bytes': 155732, 'sha256': '992c24f2ff3c013b46b9bdc7f3fdcdd1f0ca8f952870ae57893f592f3cb8ecff', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__random_1_8192.npz', 'bytes': 156881, 'sha256': '6097f4b85c8214c9da3329de20601c3c19de3ff7888a210a4b3d52851963558a', 'kind': 'reused'}];out=[]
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
