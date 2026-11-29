import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__frontoorbital_8192.npz', 'bytes': 155177, 'sha256': '80c9a2cec4ebf41ce2bd9714fb488348880e1a2070a24f0c87b1ba4e0e94edea', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__parietotemporal_8192.npz', 'bytes': 155738, 'sha256': '1327d13069792073727625ba8f92371e54f342ebd9c3100adf4f0d0b6fa1a327', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__random_1_8192.npz', 'bytes': 157885, 'sha256': '62bd79a4871fde428152fc4e15149cae477eaa960fb6df7fbb28253a1547fba0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__random_2_8192.npz', 'bytes': 156905, 'sha256': 'a45d0bdc355a731f4fe360bfae8ac48bf71180a7e10fc4c41665bbc458b4fa40', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__bilateral_8192.npz', 'bytes': 158355, 'sha256': 'b75b001b89fc69756faf3ddab83ef1fedf006fb93c6d80f73348acb8f720856c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__frontoorbital_8192.npz', 'bytes': 155657, 'sha256': 'fa291a1bce06beae5529b43a574be780ca76546589072e562053707a096f19c9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__parietotemporal_8192.npz', 'bytes': 157756, 'sha256': 'a99b89b5dcf82fb439fbc4439575e93923167e5680507027bd52dc17e84bb3b7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__random_1_8192.npz', 'bytes': 156197, 'sha256': 'fe25d172aee4b9ae1e8ef3a92bda67e7bb82aa5a60e3013b9ef8d17410a482fa', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
