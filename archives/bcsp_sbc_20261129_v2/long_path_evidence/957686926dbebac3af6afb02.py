import os,socket,sys
assert (socket.gethostname(),os.getuid(),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0',1000,'3.10.20')
import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
def exact(r):
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return dict(r,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode),mtime_ns=s.st_mtime_ns)
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_C1_pilot15_execution_request_vtsubp_v2.json');b=p.read_bytes();assert len(b)==67460 and hashlib.sha256(b).hexdigest()=='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d';q=json.loads(b)
rows=q['reused_assets'];assert len(rows)==len({r['path'] for r in rows})==92
for r in rows:exact(r)
print(json.dumps(dict(count=92,manifest_sha256=hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest())))
