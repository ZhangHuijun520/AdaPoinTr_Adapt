import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_D_FC780_20261128_v1/SBC_S_D_FC780_execution_request_mt93wz_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad';q=json.loads(b)
rows=[dict(r,kind='reused') for r in q['reused_assets']]+[dict(q['bindings'][k],kind='installed') for k in ('worker','R_credential','H_credential','B_credential')]+[dict(path=str(p),bytes=len(b),sha256='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad',kind='installed')]+[{'path': '/home/jovyan/SBC_S_D_FC780_mt93wz_transport_v1.tar.gz', 'bytes': 91901, 'sha256': '3db268d494f124a4b83afefea4530668ac03d5ba86a77ed23a71414f0c549d19', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_S_D_FC780_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 107, 'sha256': '42598edac15c224dea8c577983aa937cefd163df32a0323521e8b9233c3df158', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_S_D_FC780_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': '608fb2c6815ce2289746bc7c474aa4ccd047a0d128f619164a05fa9ab038d906', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_D_FC780_20261128_v1/S_D_authorization_v1.json', 'bytes': 446, 'sha256': '6eee4a533e4beab89554845fd50a073e1e619a6f082dbd51ef9799a079317004', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_S_D_FC780_20261128_v1/S_D_runtime_v1.json', 'bytes': 228, 'sha256': '1af19d71338b78dafdaa5c4d374166f03050e733e6c4c63b374a51bf07076b70', 'kind': 'control'}]
assert len(rows)==len({r['path'] for r in rows})==1070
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
