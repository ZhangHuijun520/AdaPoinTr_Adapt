import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__085__random_2_8192.npz', 'bytes': 156905, 'sha256': 'a45d0bdc355a731f4fe360bfae8ac48bf71180a7e10fc4c41665bbc458b4fa40'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__bilateral_8192.npz', 'bytes': 158355, 'sha256': 'b75b001b89fc69756faf3ddab83ef1fedf006fb93c6d80f73348acb8f720856c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__frontoorbital_8192.npz', 'bytes': 155657, 'sha256': 'fa291a1bce06beae5529b43a574be780ca76546589072e562053707a096f19c9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__parietotemporal_8192.npz', 'bytes': 157756, 'sha256': 'a99b89b5dcf82fb439fbc4439575e93923167e5680507027bd52dc17e84bb3b7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__random_1_8192.npz', 'bytes': 156197, 'sha256': 'fe25d172aee4b9ae1e8ef3a92bda67e7bb82aa5a60e3013b9ef8d17410a482fa'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
