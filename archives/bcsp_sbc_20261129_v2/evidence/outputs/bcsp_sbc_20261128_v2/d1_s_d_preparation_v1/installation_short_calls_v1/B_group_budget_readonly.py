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
p=clean('/home/jovyan/SBC_S_D_FC780_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==91901 and sha(p)=='3db268d494f124a4b83afefea4530668ac03d5ba86a77ed23a71414f0c549d19'
for suffix,digest in [('.sha256', '42598edac15c224dea8c577983aa937cefd163df32a0323521e8b9233c3df158'), ('.size', '608fb2c6815ce2289746bc7c474aa4ccd047a0d128f619164a05fa9ab038d906')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_S_D_FC780_execution_request_mt93wz_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import datetime
g=q['shared_matrix']['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert datetime.datetime.now(datetime.timezone.utc).timestamp()+g['time_budget']['total_remaining_phase_seconds']<=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert not os.path.lexists(root)
print(json.dumps(dict(group_budget_feasible=True,disk_free_bytes=free)))
