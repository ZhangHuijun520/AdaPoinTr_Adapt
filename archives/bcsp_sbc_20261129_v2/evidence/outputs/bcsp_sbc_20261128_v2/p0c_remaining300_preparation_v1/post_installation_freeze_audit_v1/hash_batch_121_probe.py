import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__084__random_2_8192.npz', 'bytes': 158224, 'sha256': '3f6fbd4310958f6cc077b457edc3ea3b3f6a2bf71c6d6e7b37cfd96638d16ed6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__bilateral_8192.npz', 'bytes': 157002, 'sha256': '15bb93a754a066d68be67ac31c9394e2a4122b464090eb77f81967212a4e63e1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__frontoorbital_8192.npz', 'bytes': 155177, 'sha256': '80c9a2cec4ebf41ce2bd9714fb488348880e1a2070a24f0c87b1ba4e0e94edea', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__parietotemporal_8192.npz', 'bytes': 155738, 'sha256': '1327d13069792073727625ba8f92371e54f342ebd9c3100adf4f0d0b6fa1a327', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__random_1_8192.npz', 'bytes': 157885, 'sha256': '62bd79a4871fde428152fc4e15149cae477eaa960fb6df7fbb28253a1547fba0', 'kind': 'reused'}];out=[]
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
