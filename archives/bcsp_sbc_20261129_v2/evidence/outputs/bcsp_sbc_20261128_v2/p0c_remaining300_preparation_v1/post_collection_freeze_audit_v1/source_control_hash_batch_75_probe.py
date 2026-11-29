import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__025__random_2.npz', 'bytes': 504025, 'sha256': '26010337c2ffbec4b03b3d47c54a0698a338ffa08ddcb0d3b00c3fb156e95a46'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__frontoorbital_8192.npz', 'bytes': 155072, 'sha256': '0517c5184cde2340010773569657ea1c9756591915b688a876078f652a4e596c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__parietotemporal_8192.npz', 'bytes': 156250, 'sha256': 'af84304a41c25f2f9e0a1f46b0295425172c9a0575cf9b5234197d1d831b6672'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__random_1_8192.npz', 'bytes': 156824, 'sha256': '8c3f6013c3d9f9fc38b134d82919c1e278353c544786ab8c28e26d11ef15b735'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__random_2_8192.npz', 'bytes': 157840, 'sha256': '92d07651e22cd19c481f29723e1c3b50d369b0262dcfbdba4d931e450775ad53'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
