import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__frontoorbital_8192.npz', 'bytes': 155820, 'sha256': '2d0574b44bc4d624f0597e099486838e6e1f4fb0e708bb7e953dcd7657b9ed6c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__parietotemporal_8192.npz', 'bytes': 156497, 'sha256': 'ef0fa2477905695811d77fcfcd9b3837b56981dea4e8bb8bc1ce7c7be3790185', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__random_1_8192.npz', 'bytes': 157091, 'sha256': 'ec81a2725b6c44ed1bab678b0432943e8888258ea569c5a8eff20b39fa3f8446', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__random_2_8192.npz', 'bytes': 157695, 'sha256': 'd8471e47d073360c06977b39d52f21e09fd18d41da1fb15b7a2997de843faf9a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__109__bilateral_8192.npz', 'bytes': 158428, 'sha256': 'b0028251d0c8e6ab1022fb94ae3976a870aed1e6846f3bf8c2775df99a0b92b1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__109__frontoorbital_8192.npz', 'bytes': 155266, 'sha256': '39298db70b58787e9772ad72c36a72fe922c580a675f63fd8ed75db596212dbd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__109__parietotemporal_8192.npz', 'bytes': 157239, 'sha256': '1c1bc9f998ea18b082e326b1f2a85bfd87b10a996d24e2bcd012c3a2cbbb4669', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__109__random_1_8192.npz', 'bytes': 158103, 'sha256': '6d53189b67ec5b2e7619e0c5f1df2ca57ff80e1ae0c93ed2e997a274090cf6a0', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
