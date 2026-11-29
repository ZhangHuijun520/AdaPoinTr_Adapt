import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/SBC_B_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d';q=json.loads(b)
rows=[dict(q['bindings'][k],kind='installed') for k in ('worker','R_credential','H_credential')]+[dict(path='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/SBC_B_C_FC780_execution_request_vtsubp_v1.json',bytes=len(b),sha256='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d',kind='installed')]+[dict(r,kind='reused') for r in q['reused_assets']]+[{'path': '/home/jovyan/SBC_B_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 91289, 'sha256': '8403f3bd348e440e634d63d646753974b9fe9326a68f9d31d181963933695be5', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_B_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': '69ca167183ddb6748079878f2ddbdb722825f8e9b3714ad63bf0b9e8d64400ec', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_B_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': 'e78d2a2a6d500f0aeb99dac68cce6d775c2818f0fd3f0f0f056fddea515da15f', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/B_C_authorization_v1.json', 'bytes': 428, 'sha256': '0e8b99f84747ef18d2da6400827488843293fc2978754928f3105ae6a560478f', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_C_FC780_20261129_v1/B_C_runtime_v1.json', 'bytes': 228, 'sha256': '20225103a8d83b3029f8e5dddfd764106214fa6b9255ad4b75d51fe5fe437f32', 'kind': 'control'}]
assert len(rows)==len({r['path'] for r in rows})==1044
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1044)))
