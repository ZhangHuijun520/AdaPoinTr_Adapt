import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__random_2_8192.npz', 'bytes': 158654, 'sha256': 'fae5894fd1e2c5d1ebdf8ee7fdbf88b7c26d7e2a87ee3816286f54d8ceaa811e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__009__bilateral_8192.npz', 'bytes': 156488, 'sha256': 'eaddb944645d9cc95a2674824d2c790ae26eea862be95c7184d65d0464901e0b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__009__parietotemporal_8192.npz', 'bytes': 157240, 'sha256': '050330c32435796276c9b54db6d35ef62569508e33576dc6e31a9dd130e2d813', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__009__random_1_8192.npz', 'bytes': 157549, 'sha256': '89acfa3b6180def04d7d43e2b97edf78eea673da8ed3e681bf40c99782177539', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__009__random_2_8192.npz', 'bytes': 157082, 'sha256': '43fd7207770dcbd2b2c315e3e5b851907eb7da58cdbeb1513be245d4557bd64c', 'kind': 'reused'}];out=[]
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
