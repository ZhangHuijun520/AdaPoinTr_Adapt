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
p=clean('/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v2.tar.gz');assert p.stat().st_size==18545 and sha(p)=='39209bc66e13da90092b7b338a3f6347ccff65e3647053c04ef774048e24ffd8'
for suffix,digest in [('.sha256', 'b2fdbe8aba079d4d0c62b80030b5b5701015fd6eb14b5eef9e49f7162175c117'), ('.size', 'f6b7032bb5ff14b7793b84c0c292928775b6db0d0b3fda4f36e6aeafbb98be12')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_C1_pilot15_execution_request_vtsubp_v2.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
assert len(q['reused_assets'])==92
for x in q['reused_assets']:exact(x)
print(json.dumps(dict(stage='all92_assets_verified')),flush=True)
