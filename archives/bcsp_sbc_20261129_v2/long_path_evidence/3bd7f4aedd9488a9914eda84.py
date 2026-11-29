import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_native525_20261129_v1');p=clean(root/'SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==71283
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0';q=json.loads(b)
refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']};assert len(refs)==len(q['reused_assets'])==168
for p,r in refs.items():exact(dict(path=p,**r))
print(json.dumps(dict(count=len(refs),manifest_sha256=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest())))
