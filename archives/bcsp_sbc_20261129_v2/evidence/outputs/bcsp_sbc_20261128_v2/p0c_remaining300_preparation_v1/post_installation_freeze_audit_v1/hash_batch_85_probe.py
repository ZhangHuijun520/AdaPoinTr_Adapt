import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__frontoorbital_8192.npz', 'bytes': 156008, 'sha256': '7ef15137cc576d4e220752f6d2f4abcac68153d029b75a80c9a06338af7c4e9a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__parietotemporal_8192.npz', 'bytes': 156391, 'sha256': '8ab138fe4114a0458d0be3ba0fb0cd9d51dea18b82b66b0ec27b5df8195abb0f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__random_1_8192.npz', 'bytes': 155738, 'sha256': '8f9c64e2d89d2e4c41befca0e12e43765b4473ae0705a69869acba0544de90da', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__024__bilateral_8192.npz', 'bytes': 154936, 'sha256': 'a933cad373aed244b0b203e99c096b927f8eb26edb70b222e5e7c18e810969dd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__024__frontoorbital_8192.npz', 'bytes': 155168, 'sha256': '5af52485a13335f94e01ccdc4f8484e9c4445574800eb54fb51fff15bbac6f9e', 'kind': 'reused'}];out=[]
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
