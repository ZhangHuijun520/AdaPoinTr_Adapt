
import hashlib as H,json,os,socket,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-o1g2ql-0',1000)
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
def h(b):return H.sha256(b).hexdigest()
p=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_D_native525_20261201_v1/NCP_NRSKT_D_native525_execution_request_v1.json');b=p.read_bytes();assert h(b)=='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e';q=json.loads(b)
def exact(r):
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p)
 d=H.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(2**20),b''):d.update(b)
 t=p.stat();assert d.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns),str(p)
 return p

rr=q['reused_assets'];assert len(rr)==len({r['path'] for r in rr})==176
for r in rr:exact(r)
print(json.dumps(dict(verified_assets=len(rr),total_bytes=sum(r['bytes'] for r in rr))))
