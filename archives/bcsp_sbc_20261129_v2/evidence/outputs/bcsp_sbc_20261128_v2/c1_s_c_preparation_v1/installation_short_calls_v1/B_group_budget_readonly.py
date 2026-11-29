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
p=clean('/home/jovyan/SBC_S_C_FC780_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==92554 and sha(p)=='edd6c84db4ea589feb16084ceba56a7abb6ac47e718fff70e87a1576067b1f85'
for suffix,digest in [('.sha256', '606127d1924cd1f7545e190afa980b9055b3420b2c1476cafab75d2b62071933'), ('.size', 'ede471914c7b4aafe0a5095ca02d8f058283a3190bbd3932613e01b9aafa1e2b')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_S_C_FC780_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='8e226e23583bfbe7272cd4a8676de9efccea0717e5154b968dc9ffecf5e3ad4a'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import time
from datetime import datetime
g=q['shared_matrix']['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert time.time()+g['time_budget']['total_remaining_phase_seconds']<=datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
print(json.dumps(dict(matrix_time_storage_pass=True)))
