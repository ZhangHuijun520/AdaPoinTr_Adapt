import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__092__random_2_8192.npz', 'bytes': 158287, 'sha256': 'aa46f6807cfb89a314cacdb9be76cac9ba6e29ccf1b592d5e575510f46ebccf7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__094__bilateral_8192.npz', 'bytes': 157568, 'sha256': '54fb49d9b5ded5c81e427bd937ce9533a74c5a561af34c5c3440618dc85f17bb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__094__frontoorbital_8192.npz', 'bytes': 155036, 'sha256': 'f8b000fd86507cb23a5310ab7defa775d8fd57b18646e0d625cdf7a0f4e323fd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__094__parietotemporal_8192.npz', 'bytes': 154930, 'sha256': 'e35830454406b284866527a63af2d081df1b6e6dfe33df75e797ec99ae3c8bcf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__094__random_1_8192.npz', 'bytes': 156498, 'sha256': '557a0208264c393b9d5762361f350890ec6bb30351efaac123f9c8c10e46e0f4', 'kind': 'reused'}];out=[]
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
