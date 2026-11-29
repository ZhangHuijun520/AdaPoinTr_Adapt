import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__random_2_8192.npz', 'bytes': 157975, 'sha256': '567f11144bcd0950301bd0a9920fd0fbee11b8dc6a619bd78c7f53fdda735742', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__bilateral_8192.npz', 'bytes': 156880, 'sha256': '11a2e4db1917af3ca8c64000041f4e17e69b6848bafe44072e16282d520e3427', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__frontoorbital_8192.npz', 'bytes': 153299, 'sha256': '8b536003d53632acae09a5b27ea86d4ea1b8d97dd820f708d7bde87e2d4ff727', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__parietotemporal_8192.npz', 'bytes': 156163, 'sha256': '2439b14214ca7bde11e9cefcf0e410b3891f1f438592b392c36f2af6f0f6a521', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__random_1_8192.npz', 'bytes': 156321, 'sha256': 'ca4901ba60c3c136a3b97e799a0c8b9dc3761601654ec4f610755a56c8da3fb7', 'kind': 'reused'}];out=[]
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
