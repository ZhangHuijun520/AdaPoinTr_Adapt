import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_D_FC780_20261128_v1/SBC_H_D_FC780_execution_request_mt93wz_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='038a579bf09b1d5d04f4141fb8aad41f10258545afd6d3755664e7f12f682056';q=json.loads(b)
rows=[dict(r,kind='reused') for r in q['reused_assets']]+[dict(q['bindings'][k],kind='installed') for k in ('worker','R_credential')]+[dict(path=str(p),bytes=len(b),sha256='038a579bf09b1d5d04f4141fb8aad41f10258545afd6d3755664e7f12f682056',kind='installed')]+[{'path': '/home/jovyan/SBC_H_D_FC780_mt93wz_transport_v1.tar.gz', 'bytes': 89294, 'sha256': 'cbe72389a70e093e45cf2eb3c87e337f32ba6fdfb06675edecc1decf5621e4ab', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_H_D_FC780_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 107, 'sha256': '59063bcecae4b779e4df72f529d1588ac273404eb797ba5be866c80c6e74f53a', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_H_D_FC780_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': 'a59519c39f3b5bd3ce8f96a10ee7df5c96d9383e8b64eedccb2368ef786b8651', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_D_FC780_20261128_v1/H_D_authorization_v1.json', 'bytes': 446, 'sha256': 'ebee77c455f5da4ae531c3f6c3c9eec9b91b6babe84ed41da96737db108179db', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_D_FC780_20261128_v1/H_D_runtime_v1.json', 'bytes': 228, 'sha256': '62b1df175ed639798814658fa9fb6f408f93379e3b9b0567c9b3a33a71f57b4a', 'kind': 'control'}]
assert len(rows)==len({r['path'] for r in rows})==1049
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
