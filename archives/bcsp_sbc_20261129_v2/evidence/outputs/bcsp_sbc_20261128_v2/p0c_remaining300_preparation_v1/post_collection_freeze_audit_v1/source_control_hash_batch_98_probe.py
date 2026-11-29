import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__random_2_8192.npz', 'bytes': 158462, 'sha256': '3061abe8846b2646bd0c9e4aef9465db78bf787df89fed6e15c17b491d558169'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__bilateral_8192.npz', 'bytes': 156689, 'sha256': 'd12cb632e0c571a5e3cbea1618e0c7bdc3f0cd155faf2dfcf0dc562334343e52'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__frontoorbital_8192.npz', 'bytes': 155388, 'sha256': '69b07ebb26b93b8b86fbc39dc32811e111cb54f80d54cb77c98f042448d0b3dc'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__parietotemporal_8192.npz', 'bytes': 155876, 'sha256': '89bd6ede1f1acec0fae180ff4a6e85709902e86d72bf912722e235d2aee9f97f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__random_1_8192.npz', 'bytes': 157995, 'sha256': 'd6887b6b1b04547790777cc2ece471d96148b7987275d60fcb2083d9490dedae'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
