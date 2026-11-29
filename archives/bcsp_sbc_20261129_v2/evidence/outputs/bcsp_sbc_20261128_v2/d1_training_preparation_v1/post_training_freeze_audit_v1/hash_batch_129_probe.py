import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/timm-1.0.27.dist-info/METADATA', 'bytes': 40196, 'sha256': 'b6ecaedbcaea5d0d5e431983c3df8e05113a51a2dad062e51dab0500ac6f2bb4', 'kind': 'reused'}, {'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/torch-2.4.1+cu118.dist-info/METADATA', 'bytes': 26707, 'sha256': '11606497a9792f0d040ad062064ee1c024dde8b10fc38bed361134d0b7ec429a', 'kind': 'reused'}, {'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/torch/version.py', 'bytes': 248, 'sha256': 'b10649fd636e7404398d608b84a2cacc6645e3952f043b439d4c50c95a26a1b5', 'kind': 'reused'}, {'path': '/home/jovyan/SBC_R_D_FC780_mt93wz_transport_v1.tar.gz', 'bytes': 298029, 'sha256': 'c0a7269714f8d231e976c084e0a4fe07dbbe5433b1203c146554b9b0a315e348', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_R_D_FC780_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 107, 'sha256': '9c9370f5ecad27b8e4d52982e9b56712cbd21001be247dae816cf05dd4caa10d', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_R_D_FC780_mt93wz_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': 'dfdcc6d11dca28b527dc0545782d34aaf47c58f5b73fb340341e088c9e6b9cd0', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/R_D_authorization_v1.json', 'bytes': 428, 'sha256': 'e9e7a17e5b3d94616967b30c979243fb10e595d9b5623b3be4c4977685d90816', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/R_D_runtime_v1.json', 'bytes': 228, 'sha256': '1247fd09c30bab2b5cdd270e1838d49420136e0c7ada7a78ce94abda4e786dfc', 'kind': 'control'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
