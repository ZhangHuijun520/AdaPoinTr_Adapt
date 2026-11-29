import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__random_2_8192.npz', 'bytes': 158112, 'sha256': '586bc00f2fec1dd085dbb3cdfc3d9a94eab2fb08dfc839e6d37b60bee1e28c05', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__078__bilateral_8192.npz', 'bytes': 157629, 'sha256': 'c8f90e41241f67659ae28ddb54ee33c592c569c57a373a5a8922b0a03aada4a4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__078__frontoorbital_8192.npz', 'bytes': 155906, 'sha256': 'cfc45798448c9021c3e51231afd5a025d34b2cf11b70aeb5ec9489f24d2b918e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__078__parietotemporal_8192.npz', 'bytes': 156708, 'sha256': '3f46e26b1e0ec43ed07b1c5b37d4c66fb76a5c89440ce662e36bb0e51188dbf7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__078__random_1_8192.npz', 'bytes': 157775, 'sha256': 'a74d1c928cf94fbc19e60c5c098c7a29ae9cecaf53163c41d2e860b4247158e3', 'kind': 'reused'}];out=[]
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
