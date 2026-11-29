import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__bilateral_8192.npz', 'bytes': 156479, 'sha256': '552fd535355690b90003590e0d72e2edd07184dff50d62373eb76111c6284761', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__frontoorbital_8192.npz', 'bytes': 155339, 'sha256': '5a3f7bf51e70a61738cc1f846a9c40548dbb85da76196f6c66ad55cfdac91e5c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__parietotemporal_8192.npz', 'bytes': 155403, 'sha256': 'e45f316a8e2cb6a3bf97aa62ee79b8261c4d030fe42525a74508ad244d38d334', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__random_1_8192.npz', 'bytes': 155902, 'sha256': 'd0b7036b769d89668586c6b50f876953e71a153316b80d4e8ccbbd251cce3c93', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__099__random_2_8192.npz', 'bytes': 153229, 'sha256': 'cc09a78493ad5cefb6087423d2ae7577f365d4e6d85ab1cf59566be9b0ef6bad', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__102__bilateral_8192.npz', 'bytes': 156721, 'sha256': 'bdf7b3d4479955451367339506ca7b829d764f17b47405eb772dd25a0e7726f2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__102__frontoorbital_8192.npz', 'bytes': 157093, 'sha256': '6dc99504e85e579c118d3b7701c5632bdb25019c9477c6940d9515b92830ddbc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__102__parietotemporal_8192.npz', 'bytes': 157196, 'sha256': 'a5ee9d57f325f801697321a5a661c8d181bcb0514113da903834d83b7e0f045d', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
