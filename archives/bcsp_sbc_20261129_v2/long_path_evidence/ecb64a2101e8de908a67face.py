import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__frontoorbital_8192.npz', 'bytes': 156481, 'sha256': '2ac249ac7272d564bb27f5593829b3227c811fbd775ab411486ec84a4a9716d0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__009__frontoorbital_8192.npz', 'bytes': 155532, 'sha256': 'cb2711ff823e7e725d18d9dd369ed08ba2a8ba3550a11ad53788617ec15a3504', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__012__parietotemporal_8192.npz', 'bytes': 156038, 'sha256': '0db510a5776ff89c3f9b16e9d6a8783ac17dffe1878093027b255dcb69384cd5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__parietotemporal_8192.npz', 'bytes': 157205, 'sha256': 'ce5b56127150dfd47bf27b5307c8609c3f4fe6b79360892f9415b3058a0da2ff', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__parietotemporal_8192.npz', 'bytes': 157403, 'sha256': 'c179af90f57040bac6222703f2a0e7d82826a4ea21840526982e0a2fb8afbc38', 'kind': 'reused'}];out=[]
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
