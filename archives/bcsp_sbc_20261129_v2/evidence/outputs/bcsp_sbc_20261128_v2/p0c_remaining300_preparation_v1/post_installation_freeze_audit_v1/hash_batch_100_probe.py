import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__049__random_2_8192.npz', 'bytes': 157664, 'sha256': '504d8ab1ec63084cc79d05f6cc3254ff94d4f8ff4d3236ec4e43ea3cef85576c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__bilateral_8192.npz', 'bytes': 157909, 'sha256': '24e12b37066d727e64d6b925197852a8bd0f1af783aa7eebb31f85b1906ba381', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__frontoorbital_8192.npz', 'bytes': 156448, 'sha256': 'd8244b5b722fae6e29bb5d2c4f4b122032ce1e8aad11690e1689b26a23118949', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__parietotemporal_8192.npz', 'bytes': 156017, 'sha256': 'a4ec9a10f0e0de4a171e1520972f56351926a2db9e82c134cf9351d0835f0a5d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__random_1_8192.npz', 'bytes': 157819, 'sha256': 'f8c9b01eff67a6c39119c29ffeff3fde55faec07fc6b1c09a64aa9adaa238c54', 'kind': 'reused'}];out=[]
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
