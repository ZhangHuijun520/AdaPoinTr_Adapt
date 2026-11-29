import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__109__random_2_8192.npz', 'bytes': 157388, 'sha256': '9d52cae13062d65bc771e14f59402556caefac44de940d97d17202183ec54c68', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__110__bilateral_8192.npz', 'bytes': 157960, 'sha256': '94a55a3cf3b22f4f36a4dc80c308eba4a1350ebe27b0796d4e6c66a9c7305166', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__110__frontoorbital_8192.npz', 'bytes': 156730, 'sha256': 'ed3e3a733cb20fde5718dbaf2a3011ea7bcaf55d3975f8ffe350221ba716c4dd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__110__parietotemporal_8192.npz', 'bytes': 157614, 'sha256': '4d9f3c6a958c7feed32735dc4f4b072f0ad03fbf984d05e1cb916bd49d4aa151', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__110__random_1_8192.npz', 'bytes': 155758, 'sha256': '237007a4f30d33971b197533d3210f6d080af707ef39c921e06a4b0fe045828b', 'kind': 'reused'}];out=[]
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
