import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__006__frontoorbital.npz', 'bytes': 501719, 'sha256': 'd266b315ff90f3a59742946964fc6b32493d7a4ca8194d1bba9f63eac8f7fdf8'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__009__frontoorbital.npz', 'bytes': 501829, 'sha256': '9324c7a2178ea2b08cb6c276d75ef6c612a1d272ea7ddba72f88ad24df8bc684'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__012__parietotemporal.npz', 'bytes': 503014, 'sha256': '85b0fc330de494865d429dab1076d0ccf6570d5b370f534cd568bcf1bc9e06d0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__013__parietotemporal.npz', 'bytes': 504106, 'sha256': '6f744fb6b35e7ccca8535a63ba132e7f529ed2a83f607b4e7c8252759e2e8c4a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__017__parietotemporal.npz', 'bytes': 503514, 'sha256': '2d2074cdb360d0c8a3c65c4799bf5b201e40ad3f7af93af68e1528d92b075897'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
