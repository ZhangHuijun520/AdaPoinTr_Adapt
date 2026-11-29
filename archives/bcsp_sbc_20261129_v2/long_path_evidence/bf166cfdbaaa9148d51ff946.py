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
p=clean('/home/jovyan/SBC_NRHBS_D_native525_vtsubp_transport_v2.tar.gz');assert p.stat().st_size==44698 and sha(p)=='46302eaa4aceb9170b935771b4601198c4af8d10db4b706c4953ef552e48eac9'
for suffix,digest in [('.sha256', '2bf11b1b3b4dcdf0543335012b0049259a3bb86b47da25d4ab9956ba67541773'), ('.size', '956fffad97c725ff9a530b7d6fd7af122d6747212e040c8bc3ccab0113917d06')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import datetime
g=q['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert datetime.datetime.now(datetime.timezone.utc).timestamp()+g['time_budget']['total_remaining_phase_seconds']<=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert not os.path.lexists(root)
print(json.dumps(dict(group_budget_feasible=True,disk_free_bytes=free)))
