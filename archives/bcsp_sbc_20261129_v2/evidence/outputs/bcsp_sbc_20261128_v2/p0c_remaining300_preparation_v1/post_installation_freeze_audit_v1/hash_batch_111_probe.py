import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__071__random_2_8192.npz', 'bytes': 158053, 'sha256': 'd22a2229751a5229837360c136e0deacb4b80093d388d246835acf15a67556e3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__bilateral_8192.npz', 'bytes': 158006, 'sha256': '99a9abc763da8514e8e3092d853838898e2f70ddd6c9004f51b6ef6cc6564cf7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__frontoorbital_8192.npz', 'bytes': 156347, 'sha256': '7b62dc4e80c5c63fd19b410c5f454e4f29c86587e3b960adb243e47eb90753d0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__parietotemporal_8192.npz', 'bytes': 157250, 'sha256': 'b7f22d6c69b72cf2766e16c952dc63343cab00ce1f76e5cda8e4d0fdd28a7e29', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__random_1_8192.npz', 'bytes': 155250, 'sha256': '29ad62281868318fe6986f0044a3ee76707d7d96571aad92ba0e67ea196cdcc3', 'kind': 'reused'}];out=[]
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
