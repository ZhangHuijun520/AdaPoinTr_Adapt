import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__parietotemporal_8192.npz', 'bytes': 156163, 'sha256': '3c9a61def6968be9276dd00618921045e5e508d78be8cbd538e916739123c8dd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__random_1_8192.npz', 'bytes': 157311, 'sha256': '0bf8708221b385d9a3dd63ce7df051b6b204623db92f3171210e4809986c716c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__random_2_8192.npz', 'bytes': 156561, 'sha256': '64c33ece4ee1fc59fe7d84e2841851201ab791c9948e6524ef01c7929ce66d95', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__038__bilateral_8192.npz', 'bytes': 157838, 'sha256': '22e1e04d3f4abdc667d07391fda7729eed20d9ddf38235251da60549c6266cc2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__038__frontoorbital_8192.npz', 'bytes': 155479, 'sha256': '15d83c7f71e2318b8597fff2f557fb521916469aa6b7c80fe95fa65fbfbaee21', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__038__parietotemporal_8192.npz', 'bytes': 156809, 'sha256': '333d10c41fccea7cc111cc78bc858c49efa4dabe22c1cba4f303680537bb180b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__038__random_1_8192.npz', 'bytes': 157867, 'sha256': 'ef47e3d8d4d7b1e1815e3c145727468480b3e414231e281662422a8503509407', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__038__random_2_8192.npz', 'bytes': 158272, 'sha256': '470c8856176697d7d2c62a73a0d167aaeff9571e2facabe60f689752b9f1dbdd', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
