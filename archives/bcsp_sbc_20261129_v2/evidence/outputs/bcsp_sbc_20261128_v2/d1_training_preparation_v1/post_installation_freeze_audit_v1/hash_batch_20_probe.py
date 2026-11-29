import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__bilateral_8192.npz', 'bytes': 156516, 'sha256': 'e80f2a1844f3290ad570d5f0828a803fd0454f7299d391747e83385595723e1a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__frontoorbital_8192.npz', 'bytes': 155120, 'sha256': '159890a7688fc7788887b5c9ba86473363461bf19f15589754a929aba77a6f47', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__parietotemporal_8192.npz', 'bytes': 156123, 'sha256': 'ae731c20b0f18c05e534438e0e1f51cc60f142f0cc3fa1d0e2fa3db483e490df', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__random_1_8192.npz', 'bytes': 158374, 'sha256': '8178acb0962f8c35c0064816b75c224f51566647445597b99a9f903e3aad83c0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__random_2_8192.npz', 'bytes': 156853, 'sha256': '9032b2a60a54727656db73712186b44287d42a01f949ee97941004bda9a85018', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__bilateral_8192.npz', 'bytes': 158148, 'sha256': '1a6706e7f4a6e8770bb0914d738429ba095a4d027e1bfce4814f99c746a611b9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__frontoorbital_8192.npz', 'bytes': 155967, 'sha256': '9e9545bf55b0aca67d2d940135f48933817b485547ac860b1caf5b345380594e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__parietotemporal_8192.npz', 'bytes': 156489, 'sha256': 'c16c40d59adb3dbb2ccd1d51b118e992154c929e0449cb7621820ab19266747e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
