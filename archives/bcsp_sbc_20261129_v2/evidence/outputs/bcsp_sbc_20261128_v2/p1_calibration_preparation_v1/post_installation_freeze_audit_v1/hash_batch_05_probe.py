import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__038__parietotemporal_8192.npz', 'bytes': 156809, 'sha256': '333d10c41fccea7cc111cc78bc858c49efa4dabe22c1cba4f303680537bb180b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__039__parietotemporal_8192.npz', 'bytes': 157523, 'sha256': 'c3ca06d187078c848ab7d8fa30c8392a26a5ba58eb8ecd314c54ba5d86742783', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__parietotemporal_8192.npz', 'bytes': 157631, 'sha256': '6e075945150a0636eb155766452a33ac28e60122242de19d742ef74a250473f2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__random_1_8192.npz', 'bytes': 156501, 'sha256': '1e80d57a538ac05215fecf20098700de74d424e9f03bfe56d6238350cc82a76a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__random_1_8192.npz', 'bytes': 158059, 'sha256': '0845a47d822487e45f143ec495af702b647d96c7332cc3bb74b869cd5b7fe037', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__random_1_8192.npz', 'bytes': 157995, 'sha256': 'd6887b6b1b04547790777cc2ece471d96148b7987275d60fcb2083d9490dedae', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__049__random_1_8192.npz', 'bytes': 158740, 'sha256': '69754715149dd880d8d81fa4d60a71f69d84624499628f8731ec4f59966efb43', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__random_1_8192.npz', 'bytes': 157819, 'sha256': 'f8c9b01eff67a6c39119c29ffeff3fde55faec07fc6b1c09a64aa9adaa238c54', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
