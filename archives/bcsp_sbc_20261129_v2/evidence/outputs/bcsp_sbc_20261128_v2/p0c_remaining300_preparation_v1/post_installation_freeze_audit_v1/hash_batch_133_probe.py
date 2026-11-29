import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__111__random_2_8192.npz', 'bytes': 156562, 'sha256': '0eadaa934069af3a0998bf1f93b436b63e2d427d2dc8b7c7ff22e69e14d6c4fa', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__112__bilateral_8192.npz', 'bytes': 158852, 'sha256': 'b2463eb877d374416825af6f2d2e4492701aa9bd48a388a7ec7ca84be8b46a84', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__112__frontoorbital_8192.npz', 'bytes': 157046, 'sha256': 'a61babe83e40c7456f53bc3a77b87f6b4e356144dfa2787b31a8344cd9563b70', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__112__parietotemporal_8192.npz', 'bytes': 157958, 'sha256': 'a0d9746f4585323a727dac200e7f38bad641478380a23bcbb42a0743c038ce58', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__112__random_1_8192.npz', 'bytes': 158448, 'sha256': '1af4e388bd5315ee796d8899b5b14e92163daff47198774340a9cbc9c8adaa94', 'kind': 'reused'}];out=[]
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
