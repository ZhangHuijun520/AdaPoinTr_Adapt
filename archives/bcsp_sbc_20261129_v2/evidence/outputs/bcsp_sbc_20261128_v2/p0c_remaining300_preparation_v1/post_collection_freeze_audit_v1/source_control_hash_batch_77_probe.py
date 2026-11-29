import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__parietotemporal_8192.npz', 'bytes': 157001, 'sha256': 'd72ea9a5d2bd47b6c692fa11bd5841abd93f6b712cc519f17331ab569b1744ab'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__random_1_8192.npz', 'bytes': 157511, 'sha256': '8ca212ef49f38380101f5590d9b3c9b881c1ccfa5ee1359c8211ac39847d5dd9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__random_2_8192.npz', 'bytes': 156425, 'sha256': '30943fa66e8fdb47e6cc197a8d4714cc6e7531609dc526228a612d51c3394e37'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__bilateral_8192.npz', 'bytes': 155825, 'sha256': 'b2c025c661d3ee44d99898b8a1100749a95a5ad973a72e6850c3ad4234e0c04a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__parietotemporal_8192.npz', 'bytes': 156543, 'sha256': 'bfe7cbae6808613582e16a24d7e53be5f04dbf3c78ce000a8ea08b05759fe2fc'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
