import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__random_2_8192.npz', 'bytes': 157647, 'sha256': 'fc6182a792dc030b084327e70a261ee23cd3400178fb500038a088d61e3f55df'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__bilateral_8192.npz', 'bytes': 157726, 'sha256': '984f9c82d70c00846b066695135e2042eea822b217f8cc595fb46c1099091588'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__frontoorbital_8192.npz', 'bytes': 156472, 'sha256': '6b0f19f3274a65c09fb1e721110660df77aa08834391ce4d129748f22c8c6e11'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__parietotemporal_8192.npz', 'bytes': 157082, 'sha256': '430824df8d00255b5f9f9fd108711630a7fbb2fa28c7f61cd49ed507c3642e63'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__random_1_8192.npz', 'bytes': 158128, 'sha256': 'e17c11ef90977a299e67c6066cef82f3fce56758c4c02aa40279dda0f3462c85'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
