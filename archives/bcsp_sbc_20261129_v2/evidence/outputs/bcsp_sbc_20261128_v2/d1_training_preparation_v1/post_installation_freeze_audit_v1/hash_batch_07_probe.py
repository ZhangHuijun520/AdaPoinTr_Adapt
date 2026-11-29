import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__frontoorbital_8192.npz', 'bytes': 155718, 'sha256': '62e992fe877125a3fb1c240a2a4f055e49221c48bd27152a54454e150787dac6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__parietotemporal_8192.npz', 'bytes': 156989, 'sha256': '1ce65750e86f9590972ba061d510034f8d56ece0c1a51110b98d7faf9ef9b09c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__random_1_8192.npz', 'bytes': 158045, 'sha256': '82e1271d6b85a185966b3a787efa849f7d708398c3cbad9faa8cdd1c5c453919', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__random_2_8192.npz', 'bytes': 156737, 'sha256': '06631ae03228d44f39e25014821cae32c5f162c751b842c1a8d7b6ffb2b6ff15', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__bilateral_8192.npz', 'bytes': 157900, 'sha256': '9ed719005c6757cdfdd95f95ad6a665055107852083f7f682d6e5acf1e94616e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__frontoorbital_8192.npz', 'bytes': 154995, 'sha256': '10b926df86fba34a1639cc531970fe6c50dc0e6c6e550c32e8e13bb40ca42650', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__parietotemporal_8192.npz', 'bytes': 157845, 'sha256': 'ca07ba54f8ea338d11abf864baeaa04955a0d4c5da4420a35a47eaf5db0973a5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__random_1_8192.npz', 'bytes': 155718, 'sha256': 'a597b2ad768d701b123c13b5ff2b79a28532a08b566c64843b0626d033e1ee4c', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
