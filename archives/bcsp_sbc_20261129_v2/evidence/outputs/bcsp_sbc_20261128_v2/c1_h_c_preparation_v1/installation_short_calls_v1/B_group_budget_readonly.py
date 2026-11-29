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
p=clean('/home/jovyan/SBC_H_C_FC780_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==90053 and sha(p)=='47bd36505d4e37ee25e4aba0510bd5d4157dc4d5647f1931d8fcce9acf7c7f54'
for suffix,digest in [('.sha256', '4522328180f5b87d75f136f90a0acc79eff5370d1b483c2af6a092acf574fa3a'), ('.size', 'ff3a45b275acd4b798cf3fe6d621fa0c7937d777367a89579f48ac13fc26a653')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_H_C_FC780_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='8a8006c1ebf34d281e8cb58e44601278df2b3d75c733147f2c7b64849367ce55'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import time
from datetime import datetime
g=q['shared_matrix']['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert time.time()+g['time_budget']['total_remaining_phase_seconds']<=datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(matrix_time_storage_pass=True)))
