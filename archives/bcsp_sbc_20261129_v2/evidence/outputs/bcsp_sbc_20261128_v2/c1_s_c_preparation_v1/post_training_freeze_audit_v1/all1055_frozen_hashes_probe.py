import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/SBC_S_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='8e226e23583bfbe7272cd4a8676de9efccea0717e5154b968dc9ffecf5e3ad4a';q=json.loads(b)
rows=[dict(q['bindings'][k],kind='installed') for k in ('worker','R_credential','H_credential','B_credential')]+[dict(path='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/SBC_S_C_FC780_execution_request_vtsubp_v1.json',bytes=len(b),sha256='8e226e23583bfbe7272cd4a8676de9efccea0717e5154b968dc9ffecf5e3ad4a',kind='installed')]+[dict(r,kind='reused') for r in q['reused_assets']]+[{'path': '/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz', 'bytes': 92554, 'sha256': 'edd6c84db4ea589feb16084ceba56a7abb6ac47e718fff70e87a1576067b1f85', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 108, 'sha256': '606127d1924cd1f7545e190afa980b9055b3420b2c1476cafab75d2b62071933', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz.size', 'bytes': 7, 'sha256': 'ede471914c7b4aafe0a5095ca02d8f058283a3190bbd3932613e01b9aafa1e2b', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/S_C_authorization_v1.json', 'bytes': 428, 'sha256': '6dbd4dce48930f61d685cc4da4b1c1c85197ba48a23b368afe1bc61c0129b233', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_C_FC780_20261129_v1/S_C_runtime_v1.json', 'bytes': 228, 'sha256': 'f3a208801f3cc64f5826071c6b8e0e017023a1075292a571e459092100b0a7c7', 'kind': 'control'}]
assert len(rows)==len({r['path'] for r in rows})==1055
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=1055)))
