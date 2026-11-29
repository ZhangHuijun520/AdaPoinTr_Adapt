import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__random_2_8192.npz', 'bytes': 156737, 'sha256': '06631ae03228d44f39e25014821cae32c5f162c751b842c1a8d7b6ffb2b6ff15', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__bilateral_8192.npz', 'bytes': 157900, 'sha256': '9ed719005c6757cdfdd95f95ad6a665055107852083f7f682d6e5acf1e94616e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__frontoorbital_8192.npz', 'bytes': 154995, 'sha256': '10b926df86fba34a1639cc531970fe6c50dc0e6c6e550c32e8e13bb40ca42650', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__parietotemporal_8192.npz', 'bytes': 157845, 'sha256': 'ca07ba54f8ea338d11abf864baeaa04955a0d4c5da4420a35a47eaf5db0973a5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__random_2_8192.npz', 'bytes': 158007, 'sha256': '8f7850b79b56a5ecbbe16f5497c7bb819f4f68c3d1a1d076fdb1de5fac328165', 'kind': 'reused'}];out=[]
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
