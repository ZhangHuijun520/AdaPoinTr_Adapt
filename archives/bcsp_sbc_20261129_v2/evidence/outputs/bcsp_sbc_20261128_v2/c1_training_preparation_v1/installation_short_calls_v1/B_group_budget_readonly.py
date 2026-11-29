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
p=clean('/home/jovyan/SBC_R_C_FC780_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==331529 and sha(p)=='1945ed491faf37dc14ddc27f9aa6b9aa30a0f5a918edf0527edd4e22d6e11270'
for suffix,digest in [('.sha256', 'c90f5350eb088003b62e2c87d69c1be10ea9c309a5e3f8c405fafb1c78f9565b'), ('.size', '088f27dd3e028c5a5e30bf61fa9d46e1820f0b6d414460635c62607f5f72fab6')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_R_C_FC780_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import time
from datetime import datetime
g=q['shared_matrix']['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert time.time()+g['time_budget']['total_remaining_phase_seconds']<=datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(matrix_time_storage_pass=True)))
