import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__random_2_8192.npz', 'bytes': 156853, 'sha256': '9032b2a60a54727656db73712186b44287d42a01f949ee97941004bda9a85018', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__bilateral_8192.npz', 'bytes': 158148, 'sha256': '1a6706e7f4a6e8770bb0914d738429ba095a4d027e1bfce4814f99c746a611b9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__frontoorbital_8192.npz', 'bytes': 155967, 'sha256': '9e9545bf55b0aca67d2d940135f48933817b485547ac860b1caf5b345380594e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__parietotemporal_8192.npz', 'bytes': 156489, 'sha256': 'c16c40d59adb3dbb2ccd1d51b118e992154c929e0449cb7621820ab19266747e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__random_1_8192.npz', 'bytes': 158060, 'sha256': '42a5a76eef8ea4777741601092678fbd095aa357614f0d2da1dfd5aa12aaef14', 'kind': 'reused'}];out=[]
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
