import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__frontoorbital_8192.npz', 'bytes': 154995, 'sha256': '10b926df86fba34a1639cc531970fe6c50dc0e6c6e550c32e8e13bb40ca42650', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__019__random_1_8192.npz', 'bytes': 155718, 'sha256': 'a597b2ad768d701b123c13b5ff2b79a28532a08b566c64843b0626d033e1ee4c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__frontoorbital_8192.npz', 'bytes': 156821, 'sha256': 'c33703a60b5a46d1c089504c0ccf6202dbb34dc2785b12162a49ef6083e434cf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__021__random_1_8192.npz', 'bytes': 157644, 'sha256': 'f90c5b1c146e7c335a1fc84159a7df6dc479f5d43d0e6b8f24751750e2c5eb37', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__frontoorbital_8192.npz', 'bytes': 156008, 'sha256': '7ef15137cc576d4e220752f6d2f4abcac68153d029b75a80c9a06338af7c4e9a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__023__random_2_8192.npz', 'bytes': 158413, 'sha256': '98f9aa6669b69123dd3440125bc625e35115b0bab820188700c37733c41f2787', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__024__frontoorbital_8192.npz', 'bytes': 155168, 'sha256': '5af52485a13335f94e01ccdc4f8484e9c4445574800eb54fb51fff15bbac6f9e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__024__random_2_8192.npz', 'bytes': 157781, 'sha256': '34c820b91e30226f8231eac8529f1079660c16e9e1dcba5273b7bb4c6c3a0b54', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
