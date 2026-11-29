import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__073__random_2_8192.npz', 'bytes': 157975, 'sha256': '567f11144bcd0950301bd0a9920fd0fbee11b8dc6a619bd78c7f53fdda735742'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__bilateral_8192.npz', 'bytes': 156880, 'sha256': '11a2e4db1917af3ca8c64000041f4e17e69b6848bafe44072e16282d520e3427'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__frontoorbital_8192.npz', 'bytes': 153299, 'sha256': '8b536003d53632acae09a5b27ea86d4ea1b8d97dd820f708d7bde87e2d4ff727'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__parietotemporal_8192.npz', 'bytes': 156163, 'sha256': '2439b14214ca7bde11e9cefcf0e410b3891f1f438592b392c36f2af6f0f6a521'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__074__random_1_8192.npz', 'bytes': 156321, 'sha256': 'ca4901ba60c3c136a3b97e799a0c8b9dc3761601654ec4f610755a56c8da3fb7'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
