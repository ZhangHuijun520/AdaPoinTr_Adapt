import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__parietotemporal_8192.npz', 'bytes': 156017, 'sha256': 'a4ec9a10f0e0de4a171e1520972f56351926a2db9e82c134cf9351d0835f0a5d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__random_1_8192.npz', 'bytes': 157819, 'sha256': 'f8c9b01eff67a6c39119c29ffeff3fde55faec07fc6b1c09a64aa9adaa238c54', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__random_2_8192.npz', 'bytes': 156476, 'sha256': '3d67d686e4aab8622bd9df091c1778a0c2748ef047d3001771eab2e02b58e758', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__053__bilateral_8192.npz', 'bytes': 156902, 'sha256': 'e6f088b3d89c2d3cce868d2ab3167ba4fd627d408f5e0a8023fb3faf93567af8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__053__frontoorbital_8192.npz', 'bytes': 155516, 'sha256': 'de193b5874efe774502ecda1b761efffa6f33877dc53c9357d4f66e109a91afe', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__053__parietotemporal_8192.npz', 'bytes': 157112, 'sha256': 'aebb0788b415afa99ce62aff30da7d1726712dc76d1018df6ad638a22d1f6e2e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__053__random_1_8192.npz', 'bytes': 157316, 'sha256': '4d0ca178324ae4b245bb0235b8df29d8734dfb743546d6dce644ac216e4a74f0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__053__random_2_8192.npz', 'bytes': 156982, 'sha256': '825c27f1406a725321897da8d817e0218172fe580c86a201fbef26868b3fadab', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
