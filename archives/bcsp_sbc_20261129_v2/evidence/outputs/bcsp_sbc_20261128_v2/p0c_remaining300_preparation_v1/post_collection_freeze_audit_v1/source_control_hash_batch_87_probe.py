import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__random_1_8192.npz', 'bytes': 156758, 'sha256': '44666b879789de12c671ff83e00229a2e9c31df9ff44876edb135eea5139ec86'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__bilateral_8192.npz', 'bytes': 156986, 'sha256': 'c208956624cdc1f8f76e3d756861c6f7c2b24a444b3578c8117a5009df2056ac'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__frontoorbital_8192.npz', 'bytes': 156602, 'sha256': 'eddf72c9ec37c242de11edb97bb55c3b38ba894fbe57d685b406c96a34619686'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__parietotemporal_8192.npz', 'bytes': 156711, 'sha256': 'a4015bd697144f206c741517237f81b25aabc4d7c864a2c28ac6689bab898d5f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__random_1_8192.npz', 'bytes': 156826, 'sha256': 'a5d02d6dded321b14bf762dbf375c5f12d0a661fbf8233e7c21e3878e205d94f'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
