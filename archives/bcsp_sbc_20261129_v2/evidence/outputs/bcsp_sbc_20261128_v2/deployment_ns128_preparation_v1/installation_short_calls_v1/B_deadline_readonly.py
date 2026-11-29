import os,sys,socket,json,hashlib,tarfile
from pathlib import Path,PurePosixPath
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts
 assert not any(x.is_symlink() for x in (p,*p.parents)),str(p)
 return p
def sha(p):
 s=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):s.update(b)
 return s.hexdigest()
def exact(r):
 p=clean(r['path']);assert p.is_file() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256'],str(p)
 return p
p=clean('/home/jovyan/SBC_NS_deployment128_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==19948 and sha(p)=='9b1997018d969a5564614ffd65f39115f20bd148617b0999d1aa509b9cfdf8c7'
for suffix,digest in [('.sha256', 'a35ae5ffe8ffd3a3d9b630b4477841aa9f6b4f0eef9be7e3d559c3ddeb1758e9'), ('.size', '8f95608612910b89c9913154342cd976363be62af3d9f34cd7a74dbc916b9e5e')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_NS_deployment128_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='418eeb006b144d9fa25b1fd6d860f056982428c49c0304be3fe4d118491b7de7'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import time
from datetime import datetime
assert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(original_deadline_full_budget_pass=True)))
