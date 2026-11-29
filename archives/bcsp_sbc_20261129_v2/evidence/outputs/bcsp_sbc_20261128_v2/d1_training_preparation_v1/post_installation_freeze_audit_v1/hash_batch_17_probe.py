import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__frontoorbital_8192.npz', 'bytes': 156642, 'sha256': '6dfcb395b6863ba69ffd46378b989343f5998e54a34e54c7e4da3cfba7ea6f81', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__parietotemporal_8192.npz', 'bytes': 156510, 'sha256': 'cfb96119e2679799eab494f98f859825a2410b98b3ea9753d3ec86a22c900d70', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__random_1_8192.npz', 'bytes': 158059, 'sha256': '0845a47d822487e45f143ec495af702b647d96c7332cc3bb74b869cd5b7fe037', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__045__random_2_8192.npz', 'bytes': 158462, 'sha256': '3061abe8846b2646bd0c9e4aef9465db78bf787df89fed6e15c17b491d558169', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__bilateral_8192.npz', 'bytes': 156689, 'sha256': 'd12cb632e0c571a5e3cbea1618e0c7bdc3f0cd155faf2dfcf0dc562334343e52', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__frontoorbital_8192.npz', 'bytes': 155388, 'sha256': '69b07ebb26b93b8b86fbc39dc32811e111cb54f80d54cb77c98f042448d0b3dc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__parietotemporal_8192.npz', 'bytes': 155876, 'sha256': '89bd6ede1f1acec0fae180ff4a6e85709902e86d72bf912722e235d2aee9f97f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__random_1_8192.npz', 'bytes': 157995, 'sha256': 'd6887b6b1b04547790777cc2ece471d96148b7987275d60fcb2083d9490dedae', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
