import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__061__random_2_8192.npz', 'bytes': 156136, 'sha256': 'f2e2786c928bd6233f4a33206e3fc91091e8f82446755cfc29bfa4eb3b343449'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__063__bilateral_8192.npz', 'bytes': 157288, 'sha256': 'b960a634e3239ba081f7dd732b3dcd6d55d8d9be1952c195e65e4da367f0eb89'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__063__frontoorbital_8192.npz', 'bytes': 156355, 'sha256': 'fa3322cd6002d6bd2b4fbae6c2151883cffec39111334daa6b111db683b5472e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__063__parietotemporal_8192.npz', 'bytes': 156892, 'sha256': 'b9affdf1289a7e81a216f13ddcc0fe077ed198e2df87aeb47507d5e160bc3c54'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__063__random_1_8192.npz', 'bytes': 156202, 'sha256': '53c850b1b3531b0e04ff6a9b5eb53932e832cee49b6b4a5068431e7464afb9ac'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
