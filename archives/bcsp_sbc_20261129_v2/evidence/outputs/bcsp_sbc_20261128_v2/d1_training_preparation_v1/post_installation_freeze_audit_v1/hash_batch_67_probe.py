import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__074__random_2.npz', 'bytes': 504288, 'sha256': '9a9b2be8a8b53f4de57c6d39b271c8511f8ef1d57a98e1ec8a7a1e79ae13c1dc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__075__bilateral.npz', 'bytes': 504544, 'sha256': '012ebe69a30517200dd9de38a094e16b93fd40ebdfa55e0deb9e1514fe13e88a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__075__frontoorbital.npz', 'bytes': 502708, 'sha256': '908bc92f15621ca0e5e34f2eefd2b247e82f9cbdb26b81f59dbd89a210db4be9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__075__parietotemporal.npz', 'bytes': 505153, 'sha256': '3883c656e408219b3efcfc74c4eb31049a647b7b02a146886ef85453a4b0855e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__075__random_1.npz', 'bytes': 503745, 'sha256': '3033c28804fa581b34e93c242b8d8a3f7f9ef68da32a5f0fc6316595d00ae19f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__075__random_2.npz', 'bytes': 502728, 'sha256': '47b4dc8de91d435745317cc05dc51ae1ad6acb9965062b68f7c81e90ae1278ef', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__076__bilateral.npz', 'bytes': 504971, 'sha256': '4d16f4aa210df13df54786789c95ff506c8fa9f0e18428ec8b8a6c383fc7756c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__076__frontoorbital.npz', 'bytes': 501823, 'sha256': 'be2eb04c0227c1d9b8c93339875d66787bfbf00f53d3c166134fa0be7443dbf0', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
