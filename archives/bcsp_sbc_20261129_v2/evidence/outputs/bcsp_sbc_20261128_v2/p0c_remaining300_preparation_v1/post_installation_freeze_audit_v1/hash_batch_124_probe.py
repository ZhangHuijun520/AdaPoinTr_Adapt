import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__091__random_2_8192.npz', 'bytes': 156785, 'sha256': '71b96d2460702cc6f42ff76e45479a6e31040550a54236c9e402a8e321c14b5e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__092__bilateral_8192.npz', 'bytes': 158684, 'sha256': '216071cc614f5049c37c441b6a6c127ead9b57911376e4554d5a37c0c2a11d85', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__092__frontoorbital_8192.npz', 'bytes': 156878, 'sha256': 'e8efd74816f07de30dbdba2bc4c4809151968d9fc5bcd8434d443228455ea12b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__092__parietotemporal_8192.npz', 'bytes': 155714, 'sha256': '4ee8f37622530b1369a3de3ba46e69b70d1963b2a3367a76235c275f266a06ff', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__092__random_1_8192.npz', 'bytes': 156005, 'sha256': '227794e9820aa06d7ba3802af258330c014dbfb1f60fce4246aad122589aa5b6', 'kind': 'reused'}];out=[]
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
