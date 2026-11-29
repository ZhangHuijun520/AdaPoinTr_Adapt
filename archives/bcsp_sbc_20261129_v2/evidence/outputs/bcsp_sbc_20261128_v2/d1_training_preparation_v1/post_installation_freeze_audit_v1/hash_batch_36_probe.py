import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__102__random_1_8192.npz', 'bytes': 157257, 'sha256': '7cf1a23bb7a3b484b47195ab0e88baa2375303e3a8818762df19e0d38114ebe4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__102__random_2_8192.npz', 'bytes': 157709, 'sha256': '85014e0f9af8c10aa5ffac4847bb64c4bc88012bc3a2ea24a5ff8982fa71912f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__bilateral_8192.npz', 'bytes': 157420, 'sha256': '179ae975d4a663e5bc8c1f751ccdb2ba6f8da6ba23f0ce92c689257f9fec2a13', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__frontoorbital_8192.npz', 'bytes': 155050, 'sha256': 'e3ce8ccb699e6f054830d8c99a06807532c6ba4cba198c228ca4a95c9171cdc7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__parietotemporal_8192.npz', 'bytes': 156400, 'sha256': 'fc4dc750e11c9d156cfac4d54399200655cba6485833faedb3796134570ca7c5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__random_1_8192.npz', 'bytes': 156095, 'sha256': 'd107cdaee2ed06f7f9dece3260f5295319af2226e324d91792a1c151463df653', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__105__random_2_8192.npz', 'bytes': 158437, 'sha256': '009b6d7c229b1ec0c3824d95efb9ef5371e40ebac8873711027466640deff793', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__107__bilateral_8192.npz', 'bytes': 157723, 'sha256': '5112ea051c374b94f0b733b8a6ccb24f2dc5fe1fc2148d9f4bf5cbafe541f8f4', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
