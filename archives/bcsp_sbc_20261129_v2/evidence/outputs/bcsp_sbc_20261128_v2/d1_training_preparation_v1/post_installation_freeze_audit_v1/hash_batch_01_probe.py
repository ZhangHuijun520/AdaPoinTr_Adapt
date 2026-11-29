import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/D1_matrix_budget_v1.json', 'bytes': 2024, 'sha256': '16b3c7173073fbf2343031e874e5e73134b7c5653ea3bc43112ecf139efe2acb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/SBC_R_D_FC780_execution_request_mt93wz_v1.json', 'bytes': 402676, 'sha256': '8c4e9a17c9d0458bf8c781f84615dc9f0e9f5d959d430ad6e2838e12bf695dff', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__bilateral_8192.npz', 'bytes': 158057, 'sha256': '90f41c3044029658eccde2d7e3f3182b6aac9f2af5fa3977c7d723af95acec98', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__frontoorbital_8192.npz', 'bytes': 155072, 'sha256': '0517c5184cde2340010773569657ea1c9756591915b688a876078f652a4e596c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__parietotemporal_8192.npz', 'bytes': 156250, 'sha256': 'af84304a41c25f2f9e0a1f46b0295425172c9a0575cf9b5234197d1d831b6672', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__random_1_8192.npz', 'bytes': 156824, 'sha256': '8c3f6013c3d9f9fc38b134d82919c1e278353c544786ab8c28e26d11ef15b735', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__random_2_8192.npz', 'bytes': 157840, 'sha256': '92d07651e22cd19c481f29723e1c3b50d369b0262dcfbdba4d931e450775ad53', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__bilateral_8192.npz', 'bytes': 157079, 'sha256': 'a8afe1793a9338478662b1d9b18df2bedb337dd60c3bf133c1c4284b7a22654e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
