import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1/SBC_C1_remaining300_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93';q=json.loads(b)
rows=q['reused_assets']+[q['bindings']['worker']]+[r['labels'] for r in q['cases']]+[dict(path='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1/SBC_C1_remaining300_execution_request_vtsubp_v1.json',bytes=len(b),sha256='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93')]+[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1/C1_remaining300_authorization_v1.json', 'bytes': 572, 'sha256': '85267e09c7f211dd69804156de281bea17a56d3e87bd348ad53a65c2b6676ca4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1/C1_remaining300_runtime_v1.json', 'bytes': 228, 'sha256': '72e2f87be31ea9489c6511e053a8f0a4a6a29f55d3b6c5e1cf64aa614cfb8ec6'}]
assert len(rows)==len({r['path'] for r in rows})==713
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 end=p.lstat();assert (st.st_ino,st.st_size,st.st_mtime_ns)==(end.st_ino,end.st_size,end.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=713)))
