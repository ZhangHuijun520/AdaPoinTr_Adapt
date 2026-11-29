import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__035__random_2_8192.npz', 'bytes': 155572, 'sha256': '3bdd20502d25e22d60a4020ee03ed6d48ed26e2f2822e59a09657990d3ae6a94', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__bilateral_8192.npz', 'bytes': 157736, 'sha256': '9dd61c9bf1d6b8ab4019dd35d944dbc094cf56217fe9379532709fe49f19076b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__frontoorbital_8192.npz', 'bytes': 155719, 'sha256': '80d5290405aa937f2754c4a7983f6cfc5351bbc8b65afe1525a519a444317d82', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__parietotemporal_8192.npz', 'bytes': 156163, 'sha256': '3c9a61def6968be9276dd00618921045e5e508d78be8cbd538e916739123c8dd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__random_1_8192.npz', 'bytes': 157311, 'sha256': '0bf8708221b385d9a3dd63ce7df051b6b204623db92f3171210e4809986c716c', 'kind': 'reused'}];out=[]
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
