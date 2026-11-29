import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_D_FC780_20261128_v1/SBC_B_D_FC780_execution_request_mt93wz_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='06259d63951544a5548926eddbab0a2010fde6609cd42275f10b9494940c3b93';q=json.loads(b)
rows=[dict(r,kind='reused') for r in q['reused_assets']]+[dict(q['bindings'][k],kind='installed') for k in ('worker','R_credential','H_credential')]+[dict(path=str(p),bytes=len(b),sha256='06259d63951544a5548926eddbab0a2010fde6609cd42275f10b9494940c3b93',kind='installed')]+[{'path': '/home/jovyan/SBC_B_D_FC780_mt93wz_transport_v1.tar.gz', 'bytes': 90629, 'sha256': '58b8aabd4d0f588ab74eedc5203649ca7c2c129e35e1cda478432d3f5a890b0b', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_B_D_FC780_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 107, 'sha256': 'ff58256066238c7e16185f4a724145c3894baf6ad0dad73451ce389ea89ad02d', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_B_D_FC780_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': '10ae81b6d0b454790ae6878a7e5a24f82d69f76dacff8645fa62dfefca695f0f', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_D_FC780_20261128_v1/B_D_authorization_v1.json', 'bytes': 446, 'sha256': 'ed8f962f63c4cc6dfa10738a768ff2bbe6d6ced97c42d4f073079c6c84d4f259', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_B_D_FC780_20261128_v1/B_D_runtime_v1.json', 'bytes': 228, 'sha256': '90b32468b4efac7c8eaa4093414bc91b4d91f00039f79f9b0584391bd6616dd0', 'kind': 'control'}]
assert len(rows)==len({r['path'] for r in rows})==1059
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 if r['kind'] in ('installed','control'):assert st.st_uid==1000 and st.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
refs=sorted(rows,key=lambda r:r['path'])
print(json.dumps(dict(count=len(refs),manifest_sha256=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest())))
