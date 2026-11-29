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
p=clean('/home/jovyan/SBC_B_C_FC780_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==91289 and sha(p)=='8403f3bd348e440e634d63d646753974b9fe9326a68f9d31d181963933695be5'
for suffix,digest in [('.sha256', '69ca167183ddb6748079878f2ddbdb722825f8e9b3714ad63bf0b9e8d64400ec'), ('.size', 'e78d2a2a6d500f0aeb99dac68cce6d775c2818f0fd3f0f0f056fddea515da15f')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_B_C_FC780_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='97ac6912cf17b06a2d18139832218b1141f83b5821fbe5a8cc76fa4a302bf27d'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import time
from datetime import datetime
g=q['shared_matrix']['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert time.time()+g['time_budget']['total_remaining_phase_seconds']<=datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(matrix_time_storage_pass=True)))
