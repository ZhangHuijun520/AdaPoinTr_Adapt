import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__random_1_8192.npz', 'bytes': 156429, 'sha256': 'a086c389a7207e17061012fb514c2b5f8cb0eea290ff35d17bb0832ca7926cfe'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__random_2_8192.npz', 'bytes': 157491, 'sha256': 'b101d061f8048e73b838524440452c5e65b9aacaf3449832c1057e9de3f79bbf'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__bilateral_8192.npz', 'bytes': 157308, 'sha256': '6de2a8526145c1f5ea96eb61385fcdced6cfbfa10ac04761e5af2b69addd187e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__frontoorbital_8192.npz', 'bytes': 155718, 'sha256': '62e992fe877125a3fb1c240a2a4f055e49221c48bd27152a54454e150787dac6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__parietotemporal_8192.npz', 'bytes': 156989, 'sha256': '1ce65750e86f9590972ba061d510034f8d56ece0c1a51110b98d7faf9ef9b09c'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
