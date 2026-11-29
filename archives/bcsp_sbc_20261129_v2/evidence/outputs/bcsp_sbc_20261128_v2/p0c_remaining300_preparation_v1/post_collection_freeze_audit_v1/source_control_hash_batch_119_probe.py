import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__random_2_8192.npz', 'bytes': 156932, 'sha256': '81d3e51b8e653ab00916265bb048084fb76885609643a76e1caefaed33cb33df'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__bilateral_8192.npz', 'bytes': 155912, 'sha256': '367aa2ec63d598393c97b4ac0d5ce63f29484e542566da1061b73371b52f8f86'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__frontoorbital_8192.npz', 'bytes': 156029, 'sha256': '8adeb574caaad40b8353dab9a6058c070fe9d77bdc7af6930e8f5aea7475e4b7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__parietotemporal_8192.npz', 'bytes': 156320, 'sha256': 'db63903afcec49e81441cfea3b896d34eeb649789c8fb6f31e29f00c92a08ab2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__random_1_8192.npz', 'bytes': 156113, 'sha256': 'b75d3d90200861979eb477caf22642760704201d18c6eb2bd0ab333028453a9b'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
