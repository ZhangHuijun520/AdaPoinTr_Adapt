import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/SBC_H_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55';q=json.loads(b)
rows=[dict(q['bindings'][k],kind='installed') for k in ('worker','R_credential')]+[dict(path='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/SBC_H_C_FC780_execution_request_vtsubp_v1.json',bytes=len(b),sha256='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55',kind='installed')]+[dict(r,kind='reused') for r in q['reused_assets']]+[{'path': '/home/jovyan/SBC_H_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 90053, 'sha256': '47bd36505d4e37ee25e4aba0510bd5d4157dc4d5647f1931d8fcce9acf7c7f54', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_H_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': '4522328180f5b87d75f136f90a0acc79eff5370d1b483c2af6a092acf574fa3a', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_H_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': 'ff3a45b275acd4b798cf3fe6d621fa0c7937d777367a89579f48ac13fc26a653', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/H_C_authorization_v1.json', 'bytes': 428, 'sha256': '6fb4143b5e61b165503d43ea1a738637c03ebf9fbb86cf18cb1c1c10e1151731', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1/H_C_runtime_v1.json', 'bytes': 228, 'sha256': '9d48674de7560fe2b155b5f01a0e857a0829c074d7e622054e09b780b658a489', 'kind': 'control'}]
assert len(rows)==len({r['path'] for r in rows})==1034
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1034)))
