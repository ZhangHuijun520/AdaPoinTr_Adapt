import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__019__random_1_labels.npz', 'bytes': 76817, 'sha256': '3100c01228df113ae7f2152e38615f9b88c0bf6e9130250e74ce5079217245a7', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__021__random_1_labels.npz', 'bytes': 77146, 'sha256': '34350cc4760786effea485d4cc6908bcd096fffd85bc718ddde53fac30ca5991', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__023__random_2_labels.npz', 'bytes': 78381, 'sha256': '782549f03e98e41547324e6583220dd13f2d3b8dcb0b61f1be9e8c72596e2932', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__024__random_2_labels.npz', 'bytes': 75765, 'sha256': 'e693cbce9ad15e9e271b46dbeb2fdc19b11186be55fe52070ba0a1c3e752b03d', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__025__random_2_labels.npz', 'bytes': 74115, 'sha256': 'c5c34df313d98ae5be9e698efdf57be62650c453fb0d54aa525774a121015902', 'kind': 'installed'}];out=[]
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
