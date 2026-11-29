import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__frontoorbital_8192.npz', 'bytes': 156010, 'sha256': '09fafa76c51d9abe1713f46da117f56dd610a6f44f56b84a1aa98a2b1f3f6c83', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__parietotemporal_8192.npz', 'bytes': 155732, 'sha256': '992c24f2ff3c013b46b9bdc7f3fdcdd1f0ca8f952870ae57893f592f3cb8ecff', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__random_1_8192.npz', 'bytes': 156881, 'sha256': '6097f4b85c8214c9da3329de20601c3c19de3ff7888a210a4b3d52851963558a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__random_2_8192.npz', 'bytes': 157407, 'sha256': 'efd805e8ae18ccfc6e6c2d234d62e7adc195a065df95e86ba00c5f97bba60ee2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__034__bilateral_8192.npz', 'bytes': 158061, 'sha256': '2f87f672875d3978b1bb67ea0c021f4f550d11e358f6b9ca739dd0cb12b0cb02', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__034__frontoorbital_8192.npz', 'bytes': 156615, 'sha256': 'ac2efbed96d8191cb0f19d29d7f8fe228f55d12d6e2e628b26bd37134f12f8c7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__034__parietotemporal_8192.npz', 'bytes': 156845, 'sha256': '17832af8497736bb052a592034b9d48467423eaf9b49748cd97e0e6504ad3571', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__034__random_1_8192.npz', 'bytes': 157614, 'sha256': '730731b1f4ec86e297c6208859ba23d9434bf7dc56e74c433f507c8b5bee71f7', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
