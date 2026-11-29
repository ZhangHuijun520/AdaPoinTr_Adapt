import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/completion.json', 'bytes': 246794, 'sha256': '608aa72179e6cd3102cd4b992b64bd8f0954eb55374c9776c33bc48d0acdf821', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__000__bilateral.npz', 'bytes': 504864, 'sha256': '06a96832952ddb5c2ab3f43774538f9a83e7186471e70f866f494139b67708fa', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__001__bilateral.npz', 'bytes': 502863, 'sha256': '287c70d07817ef33b77e9f5b834f94cefdada2bab9e84e6a8888607c798c2e6b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__002__bilateral.npz', 'bytes': 505912, 'sha256': '78eb33449d9ac11a56ff0d3263790eff195ace21a161e1127f7d6b9936fa887f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__003__frontoorbital.npz', 'bytes': 501076, 'sha256': 'e7fb4f48f026a9fb75a7474aa3f8f9f5222f604a0c0773180103803276b05adc', 'kind': 'reused'}];out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
