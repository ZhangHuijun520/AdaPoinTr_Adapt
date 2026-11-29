import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__random_2_8192.npz', 'bytes': 158007, 'sha256': '8f7850b79b56a5ecbbe16f5497c7bb819f4f68c3d1a1d076fdb1de5fac328165', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__bilateral_8192.npz', 'bytes': 157896, 'sha256': 'ce6966cdd6e18f2fdf46e76acabba4ef3f5a51a3ca5e8da546d9ef075a6ac629', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__frontoorbital_8192.npz', 'bytes': 156821, 'sha256': 'c33703a60b5a46d1c089504c0ccf6202dbb34dc2785b12162a49ef6083e434cf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__parietotemporal_8192.npz', 'bytes': 156859, 'sha256': '094eebc0263a4d118ee5c1180f0ec823ea66d97b6e9e7064f1e718c3ad8fb388', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__random_1_8192.npz', 'bytes': 157644, 'sha256': 'f90c5b1c146e7c335a1fc84159a7df6dc479f5d43d0e6b8f24751750e2c5eb37', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__random_2_8192.npz', 'bytes': 158191, 'sha256': '96cbab5e9501b61cf67acbfe2e7989673fa4a696769e602aea57a36fbf4ed62a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__bilateral_8192.npz', 'bytes': 158379, 'sha256': '9ff79fdc1b33537229f46a70426e37f21a92f3875b64cd58fead4fc6c82713a5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__frontoorbital_8192.npz', 'bytes': 156008, 'sha256': '7ef15137cc576d4e220752f6d2f4abcac68153d029b75a80c9a06338af7c4e9a', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
