import os,socket,sys
assert (socket.gethostname(),os.getuid(),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0',1000,'3.10.20')
import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/SBC_C1_pilot15_execution_request_vtsubp_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375';q=json.loads(b)
rows=q['reused_assets']+[q['bindings'][k] for k in ('prefix','scope')]+[r['labels'] for r in q['cases']];refs={}
for r in rows:
 if r['path'] in refs:assert refs[r['path']]==r
 refs[r['path']]=r
assert len(refs)==92
for r in refs.values():
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(count=92,manifest_sha256=hashlib.sha256(json.dumps(list(refs.values()),sort_keys=True,separators=(',',':')).encode()).hexdigest())))
