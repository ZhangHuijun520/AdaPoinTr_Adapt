import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__random_1_labels.npz', 'bytes': 73147, 'sha256': 'e03e4d58503e9e297fc2b5d6f69168f335065c63bcc85b40d58a1eb29acb4803', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__random_2_labels.npz', 'bytes': 76012, 'sha256': 'a255898daf9e24462371ad422c228ad749b1f6ee101729f52f98bfe2e2f32629', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__bilateral_labels.npz', 'bytes': 75880, 'sha256': '605af5de5c25e06a05cb92799b97a93e4350c4e681bdfdff7dab698972e65923', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__frontoorbital_labels.npz', 'bytes': 72604, 'sha256': '94fcd847c69197a9da6edd25fbbf5c82c506121f2a3994877974bb67805d9474', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__parietotemporal_labels.npz', 'bytes': 75515, 'sha256': '5c347630850232463d5795efe8dc14d6b1574977853ffb5c2520c4b3ab4c7174', 'kind': 'installed'}];out=[]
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
