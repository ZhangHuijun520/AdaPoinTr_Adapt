import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__random_2_8192.npz', 'bytes': 157531, 'sha256': '6ed411d8d7dab59ad85065c5793ec92f170614f1fcd84bede38601beca2d7e58', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__bilateral_8192.npz', 'bytes': 158864, 'sha256': 'ca051101ffdf5224163095bf03e8539a6d90a550a8565f5281cf118fba84f78b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__frontoorbital_8192.npz', 'bytes': 156642, 'sha256': '6dfcb395b6863ba69ffd46378b989343f5998e54a34e54c7e4da3cfba7ea6f81', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__parietotemporal_8192.npz', 'bytes': 156510, 'sha256': 'cfb96119e2679799eab494f98f859825a2410b98b3ea9753d3ec86a22c900d70', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__random_1_8192.npz', 'bytes': 158059, 'sha256': '0845a47d822487e45f143ec495af702b647d96c7332cc3bb74b869cd5b7fe037', 'kind': 'reused'}];out=[]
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
