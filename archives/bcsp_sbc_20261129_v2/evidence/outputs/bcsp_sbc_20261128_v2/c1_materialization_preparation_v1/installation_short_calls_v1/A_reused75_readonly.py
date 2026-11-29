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
p=clean('/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v1.tar.gz');assert p.stat().st_size==1153395 and sha(p)=='358a640214ac7334e2f3f0b41e277ec41ed5f445b020d35a8744879bb6f82e9c'
for suffix,digest in [('.sha256', '22ed34a37831a4a3828989916860ae4927776aa8d275d18386dbc21eddfbef08'), ('.size', '1f0264a61c5581245da2d5cc6f500af6816938f166f539b9b23293c18188558e')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_C1_pilot15_execution_request_vtsubp_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
assert len(q['reused_assets'])==75
for x in q['reused_assets']:exact(x)
print(json.dumps(dict(stage='all75_assets_verified')),flush=True)
