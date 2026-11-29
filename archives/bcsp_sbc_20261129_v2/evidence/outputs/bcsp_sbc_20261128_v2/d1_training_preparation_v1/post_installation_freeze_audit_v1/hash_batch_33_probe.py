import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__089__random_2_8192.npz', 'bytes': 158228, 'sha256': '819f741b3e4dd2fdbe9dae13fbac90e7f51eb4103eb516e523afc068fc6678b1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__091__bilateral_8192.npz', 'bytes': 157325, 'sha256': '42e14c1bf3f5774d317a4000a516c02c9039152362d35b7c23e0eb249c48a5b1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__091__frontoorbital_8192.npz', 'bytes': 155585, 'sha256': '8b248de278bfea636db8987a0ef17c72a39fc5d587978f91de0139e4a00d5568', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__091__parietotemporal_8192.npz', 'bytes': 156189, 'sha256': 'f2d5a99826f434f1e18aaa5df6ea200d72d4c807fd5b96591cac15a28dd998b8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__091__random_1_8192.npz', 'bytes': 157061, 'sha256': '59238d8247baea174e71a7f05902a53e4e7ab01ab9451446cf21cc11a76d350f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__091__random_2_8192.npz', 'bytes': 156785, 'sha256': '71b96d2460702cc6f42ff76e45479a6e31040550a54236c9e402a8e321c14b5e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__092__bilateral_8192.npz', 'bytes': 158684, 'sha256': '216071cc614f5049c37c441b6a6c127ead9b57911376e4554d5a37c0c2a11d85', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__092__frontoorbital_8192.npz', 'bytes': 156878, 'sha256': 'e8efd74816f07de30dbdba2bc4c4809151968d9fc5bcd8434d443228455ea12b', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
