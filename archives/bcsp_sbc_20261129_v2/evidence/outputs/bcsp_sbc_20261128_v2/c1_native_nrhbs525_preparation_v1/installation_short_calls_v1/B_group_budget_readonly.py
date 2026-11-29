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
p=clean('/home/jovyan/SBC_NRHBS_C_native525_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==42269 and sha(p)=='39e6f42e385767d12fbd98da50a92606130d766f03c7c1b7b358e6ed4f2209b3'
for suffix,digest in [('.sha256', '4fab1383728ef80f3cca8c8a01e4a4bb02207beb18812103ac0153c4dd0b3fc9'), ('.size', 'af23eb303a635b3410580ab26715aafc6f9bca382a05cfc656f8896e89e2da26')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='a5ab68cf24717d981ccd411273f31ee47ada448632cbf4c9774398088d8a67c4'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import datetime
g=q['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert datetime.datetime.now(datetime.timezone.utc).timestamp()+g['time_budget']['total_remaining_phase_seconds']<=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert not os.path.lexists(root)
print(json.dumps(dict(group_budget_feasible=True,disk_free_bytes=free)))
