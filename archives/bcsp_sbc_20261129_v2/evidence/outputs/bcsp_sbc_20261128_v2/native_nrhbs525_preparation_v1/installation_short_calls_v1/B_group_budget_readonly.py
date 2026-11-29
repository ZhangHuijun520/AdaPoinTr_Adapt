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
p=clean('/home/jovyan/SBC_NRHBS_D_native525_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==43025 and sha(p)=='87a968cc5fb3091bcd030f1a57cd226b04eb823bcd78404de6e41d97a5d4c5da'
for suffix,digest in [('.sha256', 'de3453149cec00ffd0f270c76a632ef57599423ec85df283c73dd8118817b988'), ('.size', '0fe1404e8e763a953150f85e27d5c2a3fd6e5ec15ead4d8ec00a6e225c83e9c2')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_NRHBS_D_native525_execution_request_mt93wz_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='6314c57107e9df25b4956ab6fee3ee1e842f655b133953ec5033c96674d135a1'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
import datetime
g=q['group_budget'];v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert datetime.datetime.now(datetime.timezone.utc).timestamp()+g['time_budget']['total_remaining_phase_seconds']<=datetime.datetime.fromisoformat(g['time_budget']['hard_deadline_UTC']).timestamp()
assert free>=g['resource_budget']['conservative_total_remaining_storage_bytes']
assert not os.path.lexists(root)
print(json.dumps(dict(group_budget_feasible=True,disk_free_bytes=free)))
