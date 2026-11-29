import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__038__random_2_8192.npz', 'bytes': 158272, 'sha256': '470c8856176697d7d2c62a73a0d167aaeff9571e2facabe60f689752b9f1dbdd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__039__bilateral_8192.npz', 'bytes': 156335, 'sha256': '9e88cea3401d512663b198935d5fa42b7a03b8ab9bd646345d165e251edd9eee', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__039__frontoorbital_8192.npz', 'bytes': 156289, 'sha256': '0ce709a423273e042878768de6247951df07358b7cc2a19108abee22b006132e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__039__parietotemporal_8192.npz', 'bytes': 157523, 'sha256': 'c3ca06d187078c848ab7d8fa30c8392a26a5ba58eb8ecd314c54ba5d86742783', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__039__random_1_8192.npz', 'bytes': 158303, 'sha256': '9df2529a2aa324b6c47429bfe15a56a455a7408ffb6ac504969a02dc323e2a8a', 'kind': 'reused'}];out=[]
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
