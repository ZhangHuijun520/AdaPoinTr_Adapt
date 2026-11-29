import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__random_1_8192.npz', 'bytes': 157670, 'sha256': 'e791d6ddbaa6aaec2b86f00cdddc89d4e8e7407d9ebe1a064a54ef87d023a175', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__041__random_2_8192.npz', 'bytes': 156823, 'sha256': 'c143c3bdf392a75d48c5c01c4c867d7617e8b007e8dc2f745658a4afebf3682a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__bilateral_8192.npz', 'bytes': 157674, 'sha256': 'd3a304077c5822f5eb6d3257560f0e646748dd49ea4f80d52a0d1eedf8f3dfe9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__frontoorbital_8192.npz', 'bytes': 155461, 'sha256': '5622b6507ad0cb030b1167a10e75b19770e56d62f5460c0c023cddc99302ef01', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__parietotemporal_8192.npz', 'bytes': 156177, 'sha256': 'c90722fb42d2362bd6efa8eb92ed56d7a42a95121230f3a84060eca1a0e13768', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__random_1_8192.npz', 'bytes': 156501, 'sha256': '1e80d57a538ac05215fecf20098700de74d424e9f03bfe56d6238350cc82a76a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__042__random_2_8192.npz', 'bytes': 157531, 'sha256': '6ed411d8d7dab59ad85065c5793ec92f170614f1fcd84bede38601beca2d7e58', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__bilateral_8192.npz', 'bytes': 158864, 'sha256': 'ca051101ffdf5224163095bf03e8539a6d90a550a8565f5281cf118fba84f78b', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
