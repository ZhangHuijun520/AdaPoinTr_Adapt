import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__075__random_2_8192.npz', 'bytes': 156268, 'sha256': 'ebadfc24c398dba7d6a8b1ba5212b905ce3716fbb3dabb6dc8d3042042d3c5d6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__bilateral_8192.npz', 'bytes': 157911, 'sha256': '6e6f6ab64aa94ea4708f40a1fb6eda68d236238970c90936177cd2e5f0e5c5f4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__frontoorbital_8192.npz', 'bytes': 156596, 'sha256': 'ce7338e032e4c9c029c368caff5ff169cff3a6ed8db5f79ca92fd70d90a9090b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__parietotemporal_8192.npz', 'bytes': 157581, 'sha256': 'ec31c6181a99fdc4cf6734161809a67e2ad6a4d49adb1942339248058b9dd375', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__random_1_8192.npz', 'bytes': 157095, 'sha256': 'fbc33d2b85d10f0597c41b4548badbbf4c95493671a125c63662c4edf0192aba', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__random_2_8192.npz', 'bytes': 158112, 'sha256': '586bc00f2fec1dd085dbb3cdfc3d9a94eab2fb08dfc839e6d37b60bee1e28c05', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__078__bilateral_8192.npz', 'bytes': 157629, 'sha256': 'c8f90e41241f67659ae28ddb54ee33c592c569c57a373a5a8922b0a03aada4a4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__078__frontoorbital_8192.npz', 'bytes': 155906, 'sha256': 'cfc45798448c9021c3e51231afd5a025d34b2cf11b70aeb5ec9489f24d2b918e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
