import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__frontoorbital_8192.npz', 'bytes': 155848, 'sha256': '2479293b4004cf8306e2037e2d95e778dde727e92609275cbce71d2f46a67857'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__random_1_8192.npz', 'bytes': 156482, 'sha256': '2fb80c19b6cec328edd753b7258f581fba946fa7df2821849c38427287491f46'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__random_2_8192.npz', 'bytes': 156083, 'sha256': 'd3dbdfafdf1c272b55efe2b98e43bcc2cc3ea75f1133e0fcf6408af5c0c07d0c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__bilateral_8192.npz', 'bytes': 158225, 'sha256': 'cbd80279a430ad13502c4f2d29e786de6b499b8a82a57352de41150e779ad9ce'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__frontoorbital_8192.npz', 'bytes': 156379, 'sha256': 'a25a69f9fbd84a5f84d1d39227a6dc09dcfcc923dd4a956d4a2ee924a3f70e36'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
