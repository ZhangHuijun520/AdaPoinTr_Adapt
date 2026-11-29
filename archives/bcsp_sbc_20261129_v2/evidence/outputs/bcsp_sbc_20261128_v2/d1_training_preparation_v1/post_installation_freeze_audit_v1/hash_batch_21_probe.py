import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__random_1_8192.npz', 'bytes': 158060, 'sha256': '42a5a76eef8ea4777741601092678fbd095aa357614f0d2da1dfd5aa12aaef14', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__random_2_8192.npz', 'bytes': 157647, 'sha256': 'fc6182a792dc030b084327e70a261ee23cd3400178fb500038a088d61e3f55df', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__bilateral_8192.npz', 'bytes': 157726, 'sha256': '984f9c82d70c00846b066695135e2042eea822b217f8cc595fb46c1099091588', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__frontoorbital_8192.npz', 'bytes': 156472, 'sha256': '6b0f19f3274a65c09fb1e721110660df77aa08834391ce4d129748f22c8c6e11', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__parietotemporal_8192.npz', 'bytes': 157082, 'sha256': '430824df8d00255b5f9f9fd108711630a7fbb2fa28c7f61cd49ed507c3642e63', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__random_1_8192.npz', 'bytes': 158128, 'sha256': 'e17c11ef90977a299e67c6066cef82f3fce56758c4c02aa40279dda0f3462c85', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__random_2_8192.npz', 'bytes': 157857, 'sha256': '77d8bcf36b895a0a6f2f8fd72c78b579556d874ddf38282c0bbc1873cc7ecd55', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__bilateral_8192.npz', 'bytes': 157625, 'sha256': 'c2537671a30afac0ec973db6ad7231e16d17724693dbdb5da5c9a3e514bd22f1', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
