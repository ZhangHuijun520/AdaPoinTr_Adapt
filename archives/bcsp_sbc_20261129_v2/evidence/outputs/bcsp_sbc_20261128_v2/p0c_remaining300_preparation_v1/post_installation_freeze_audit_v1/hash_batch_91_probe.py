import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__034__random_2_8192.npz', 'bytes': 157251, 'sha256': '7531f00e926fbd31a74a9ccdc48738e3f17d0c1c42dcef85a82af137cb7532fe', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__035__bilateral_8192.npz', 'bytes': 156784, 'sha256': '97c09e7097da211e9d5885bbc53886afff30d6f57e7225bce928d6dabc5939c5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__035__frontoorbital_8192.npz', 'bytes': 155428, 'sha256': '8582ffa7b1aa4167a5fbdce790bce9252f959b28638e1b552b5230e5851994b9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__035__parietotemporal_8192.npz', 'bytes': 156948, 'sha256': 'b1cb11d9b7684de9398b0eef64eb71e43dda3e0cb1e8eeeaffba97a7de567460', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__035__random_1_8192.npz', 'bytes': 155681, 'sha256': '09ade16d4473e899e079e2e21c3a5b4e58ba85c7a217119faba5d47cd971d28e', 'kind': 'reused'}];out=[]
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
