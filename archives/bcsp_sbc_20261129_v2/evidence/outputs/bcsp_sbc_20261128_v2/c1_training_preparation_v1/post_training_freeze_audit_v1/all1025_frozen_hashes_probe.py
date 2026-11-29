import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369';q=json.loads(b)
rows=[dict(q['bindings'][k],kind='installed') for k in ('worker','core','adapter','loss','contract','order','initial','assets','lambdas','group_budget')]+[dict(path='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json',bytes=len(b),sha256='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369',kind='installed')]+[dict(r,kind='reused') for r in q['reused_assets']]+[{'path': '/home/jovyan/SBC_R_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 331529, 'sha256': '1945ed491faf37dc14ddc27f9aa6b9aa30a0f5a918edf0527edd4e22d6e11270', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_R_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': 'c90f5350eb088003b62e2c87d69c1be10ea9c309a5e3f8c405fafb1c78f9565b', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_R_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 8, 'sha256': '088f27dd3e028c5a5e30bf61fa9d46e1820f0b6d414460635c62607f5f72fab6', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/R_C_authorization_v1.json', 'bytes': 428, 'sha256': '0d56d6d13a6a94c2c9f1ecb302e3affb26b277a1eea6ee8cc053d98a53253c10', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1/R_C_runtime_v1.json', 'bytes': 228, 'sha256': '6e6ed234f45a8ba3dbde25895d5e14a1356ca5e87872e3bc4f6b073c129062fd', 'kind': 'control'}]
assert len(rows)==len({r['path'] for r in rows})==1025
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1025)))
