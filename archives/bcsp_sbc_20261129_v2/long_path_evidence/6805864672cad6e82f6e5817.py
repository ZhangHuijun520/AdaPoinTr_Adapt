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
p=clean('/home/jovyan/SBC_C1_remaining300_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==22549380 and sha(p)=='398c108cb5ada3dd36a8ca9569606b2c287bda2137b5ac27cc7ae865efb67586'
for suffix,digest in [('.sha256', '741030e9668cd86917633857b8c3ddb32bbb480b4449c2e4a877a8bfda147a27'), ('.size', 'e23b766820e668efbd478acceb4281aa38f033b1304c1b905678d0f67d73bcb1')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_C1_remaining300_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import time
from datetime import datetime
assert time.time()+q['resources']['wall_seconds']<=datetime.fromisoformat(q['deadline_UTC']).timestamp()
print(json.dumps(dict(deadline_full_budget_pass=True)))
