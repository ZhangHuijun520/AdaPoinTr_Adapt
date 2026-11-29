import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
import json,hashlib,stat
from pathlib import Path
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d';q=json.loads(b)
rows=q['reused_assets']+[q['bindings']['worker'],dict(path='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/SBC_C1_pilot15_execution_request_vtsubp_v2.json',bytes=len(b),sha256='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d')]+[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/C1_pilot15_authorization_v2.json', 'bytes': 525, 'sha256': '933384b214b7592b542e2744af416ca56c1ec53e31dd25ca420d4d1deec28df6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2/C1_pilot15_runtime_v2.json', 'bytes': 228, 'sha256': '8fcfd5fafbd2a6363850ab915d51a3808c2c4fbb677b0e30e624ad6a696204cf'}]
assert len(rows)==len({r['path'] for r in rows})==96
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=96)))
