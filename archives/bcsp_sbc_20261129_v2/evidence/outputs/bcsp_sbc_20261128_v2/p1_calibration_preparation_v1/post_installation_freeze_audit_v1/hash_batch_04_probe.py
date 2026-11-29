import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__frontoorbital_8192.npz', 'bytes': 155819, 'sha256': '60d9f24dbd83644072535cf494fb9a0e351eef6e750c1a28cb06bb2a2f24a8c3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__random_2_8192.npz', 'bytes': 157159, 'sha256': '981276918a0cd52260392aac120cb798aac63a7a29c7bc5b1758f61de84f9a29', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__frontoorbital_8192.npz', 'bytes': 156602, 'sha256': 'eddf72c9ec37c242de11edb97bb55c3b38ba894fbe57d685b406c96a34619686', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__028__parietotemporal_8192.npz', 'bytes': 157043, 'sha256': '7e32a3d2e4298e480969b4d41189fbd9b3a999ba07931208cc06dc910e915eb3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__parietotemporal_8192.npz', 'bytes': 155732, 'sha256': '992c24f2ff3c013b46b9bdc7f3fdcdd1f0ca8f952870ae57893f592f3cb8ecff', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__034__parietotemporal_8192.npz', 'bytes': 156845, 'sha256': '17832af8497736bb052a592034b9d48467423eaf9b49748cd97e0e6504ad3571', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__035__parietotemporal_8192.npz', 'bytes': 156948, 'sha256': 'b1cb11d9b7684de9398b0eef64eb71e43dda3e0cb1e8eeeaffba97a7de567460', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__036__parietotemporal_8192.npz', 'bytes': 156163, 'sha256': '3c9a61def6968be9276dd00618921045e5e508d78be8cbd538e916739123c8dd', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
