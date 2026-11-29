import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__frontoorbital_8192.npz', 'bytes': 157350, 'sha256': '0e1dbd5c8cd4a16f072a1bfb171128fb1640847cd6de85178c408e83ccceca1f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__parietotemporal_8192.npz', 'bytes': 157711, 'sha256': '425677084064fa7b357abe7022f285c4851f5c5f4bfcd26d260dc2df7cb769a3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__random_1_8192.npz', 'bytes': 157909, 'sha256': '1707481e9f307f436cde79846d15d87924a08f5ef885340afef7cd5b6bbe7a58', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__random_2_8192.npz', 'bytes': 157740, 'sha256': '492e0f24a63a142901657b4a009564b023fcee57ed320880af892b024bc599ae', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__061__bilateral_8192.npz', 'bytes': 155452, 'sha256': '996303b16bde9b325b45fa8c8fd5a1b24585f5ec0bfcbd48f68db38b18ce9751', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__061__frontoorbital_8192.npz', 'bytes': 155543, 'sha256': '0a24358f54c3fb028a6f672bf843916f040f320eba9292efe29e2eabaa15caa9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__061__parietotemporal_8192.npz', 'bytes': 157139, 'sha256': '278b77bdcebf3fe73aeb75d2447c4259f7b09a21e1b30934b9af9ef91620e2c3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__061__random_1_8192.npz', 'bytes': 157018, 'sha256': '3f2617cf3fc1a82674d103cafa2af659d58e693f9316fdbe0d37680d0450bc03', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
