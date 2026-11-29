import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__012__bilateral_8192.npz', 'bytes': 156796, 'sha256': '3d1cd6d7cc4378580ed24f4a0907c05eacfd118cd608ea9a3ca0d9cb2384b5f3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__012__frontoorbital_8192.npz', 'bytes': 155362, 'sha256': 'fbe0d03e7865cffe383f5ff0b52c9a7afa401da8c9de350dee41487be95e503d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__012__parietotemporal_8192.npz', 'bytes': 156038, 'sha256': '0db510a5776ff89c3f9b16e9d6a8783ac17dffe1878093027b255dcb69384cd5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__012__random_1_8192.npz', 'bytes': 156462, 'sha256': '3fe82c95f022b8a09cacd12228ad97c3d2001f564ae49318019d20df62b2ca1a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__012__random_2_8192.npz', 'bytes': 154945, 'sha256': 'fb8a756e2039e7970f928266d5c349ced4a8fc6f7211225308b3d79ac61169d1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__bilateral_8192.npz', 'bytes': 157485, 'sha256': '39f39ea40e5d89adffd9e04d7c0c3a763f803f1f6a937fe1b01a8916eface4d7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__frontoorbital_8192.npz', 'bytes': 155848, 'sha256': '2479293b4004cf8306e2037e2d95e778dde727e92609275cbce71d2f46a67857', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__parietotemporal_8192.npz', 'bytes': 157205, 'sha256': 'ce5b56127150dfd47bf27b5307c8609c3f4fe6b79360892f9415b3058a0da2ff', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
