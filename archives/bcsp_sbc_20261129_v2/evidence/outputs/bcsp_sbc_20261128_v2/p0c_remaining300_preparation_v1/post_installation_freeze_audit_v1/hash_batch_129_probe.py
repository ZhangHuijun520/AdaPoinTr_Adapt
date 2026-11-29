import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__random_2_8192.npz', 'bytes': 158437, 'sha256': '009b6d7c229b1ec0c3824d95efb9ef5371e40ebac8873711027466640deff793', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__bilateral_8192.npz', 'bytes': 157723, 'sha256': '5112ea051c374b94f0b733b8a6ccb24f2dc5fe1fc2148d9f4bf5cbafe541f8f4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__frontoorbital_8192.npz', 'bytes': 155820, 'sha256': '2d0574b44bc4d624f0597e099486838e6e1f4fb0e708bb7e953dcd7657b9ed6c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__parietotemporal_8192.npz', 'bytes': 156497, 'sha256': 'ef0fa2477905695811d77fcfcd9b3837b56981dea4e8bb8bc1ce7c7be3790185', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__random_1_8192.npz', 'bytes': 157091, 'sha256': 'ec81a2725b6c44ed1bab678b0432943e8888258ea569c5a8eff20b39fa3f8446', 'kind': 'reused'}];out=[]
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
