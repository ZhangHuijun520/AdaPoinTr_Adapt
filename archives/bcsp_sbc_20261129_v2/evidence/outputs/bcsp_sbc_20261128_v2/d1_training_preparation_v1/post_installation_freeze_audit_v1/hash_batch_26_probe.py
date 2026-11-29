import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__random_1_8192.npz', 'bytes': 155250, 'sha256': '29ad62281868318fe6986f0044a3ee76707d7d96571aad92ba0e67ea196cdcc3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__random_2_8192.npz', 'bytes': 158068, 'sha256': 'e02966d055a9523065a1bf04baa5106d1950985982c4843e9261727524c02e2f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__bilateral_8192.npz', 'bytes': 155859, 'sha256': '4fe4dd599127ed8217880e4f97ea8b50799af9829de39854ce46fdc91c077ec4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__frontoorbital_8192.npz', 'bytes': 154005, 'sha256': 'e80f9d4908757619ccc4057e622dfbaaed57c3f1b0b7498707f7f63e5b9ece43', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__parietotemporal_8192.npz', 'bytes': 157681, 'sha256': '205d462c5b3e411d85a3deb3eee6b7afdfda2cca9d54d3beeb611fe2c9e15f1a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__random_1_8192.npz', 'bytes': 158074, 'sha256': '9307988a66b211d02aabb076b2e125b91dc90e93e908011db533a4f1fc3f2d67', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__random_2_8192.npz', 'bytes': 157975, 'sha256': '567f11144bcd0950301bd0a9920fd0fbee11b8dc6a619bd78c7f53fdda735742', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__bilateral_8192.npz', 'bytes': 156880, 'sha256': '11a2e4db1917af3ca8c64000041f4e17e69b6848bafe44072e16282d520e3427', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
