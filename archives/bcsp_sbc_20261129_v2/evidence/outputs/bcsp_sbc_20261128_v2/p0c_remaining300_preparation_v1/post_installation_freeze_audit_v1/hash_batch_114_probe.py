import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__random_2_8192.npz', 'bytes': 156721, 'sha256': '38d158514025445c9f45409a2bf20f1d97be70dcc6ce7194ec0e148ee25d03e7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__075__bilateral_8192.npz', 'bytes': 156668, 'sha256': '5fbb9d2d1db43a51d6eb95975bd36171a99be8574a7dd0682484627e4fd8d480', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__075__frontoorbital_8192.npz', 'bytes': 155425, 'sha256': '90ee27eee115de7b5e0d15e730e12f8345a7023c1f134d2fecc419b0fcf14466', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__075__parietotemporal_8192.npz', 'bytes': 156681, 'sha256': 'df89f2584d08444791ee1aa5a45c6a7cd711a359c375fb154d18ec9f04eaaa5d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__075__random_1_8192.npz', 'bytes': 156583, 'sha256': '98b960f8912af399b2f3c9190108351b2a6386640651d5a2767af309879d48fd', 'kind': 'reused'}];out=[]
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
