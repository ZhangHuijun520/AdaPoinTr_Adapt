import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__018__random_1.npz', 'bytes': 505259, 'sha256': '14dc63390704d10e58929707293f17fa5469d351516846df933099b9ae04ba43'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__019__random_1.npz', 'bytes': 502588, 'sha256': '833fa0a3576708f00fed922f875ca91dd4a3d9944be8fd7ce1b6262ea0f393b6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__021__random_1.npz', 'bytes': 504493, 'sha256': '3b6c30c8ee6b6bebcbedde1ff8e3067afac1043b41b75a107192cfba6facce04'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__023__random_2.npz', 'bytes': 505676, 'sha256': 'c531bff35f580fc943e972efbf4753bec22e370dfaf84cf4dd8f108068113556'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__024__random_2.npz', 'bytes': 504151, 'sha256': 'e70fd3c45badcb5738ae42ce576a8cc7195b5342a31c83237a5f84eb0275745d'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
