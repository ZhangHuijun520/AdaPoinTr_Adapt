import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__075__random_2_8192.npz', 'bytes': 156268, 'sha256': 'ebadfc24c398dba7d6a8b1ba5212b905ce3716fbb3dabb6dc8d3042042d3c5d6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__bilateral_8192.npz', 'bytes': 157911, 'sha256': '6e6f6ab64aa94ea4708f40a1fb6eda68d236238970c90936177cd2e5f0e5c5f4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__frontoorbital_8192.npz', 'bytes': 156596, 'sha256': 'ce7338e032e4c9c029c368caff5ff169cff3a6ed8db5f79ca92fd70d90a9090b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__parietotemporal_8192.npz', 'bytes': 157581, 'sha256': 'ec31c6181a99fdc4cf6734161809a67e2ad6a4d49adb1942339248058b9dd375'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__076__random_1_8192.npz', 'bytes': 157095, 'sha256': 'fbc33d2b85d10f0597c41b4548badbbf4c95493671a125c63662c4edf0192aba'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
