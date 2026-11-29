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
p=clean('/home/jovyan/SBC_P1_calibration_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==62973 and sha(p)=='810a2ec9acc54a5f1d67495a7b9eae89ae445c22b406d915d940ac6de7c5921b'
for suffix,digest in [('.sha256', '10fe4dcdea8eb6602f7875b955035f823fa7acc141143d1ba70bc26a1341613f'), ('.size', '2f6bc22238c4808488fdeca3b5d65046624701af7700d7eb9df9270664679354')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_P1_calibration_execution_request_mt93wz_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
assert len(q['reused_assets'])==215
for x in q['reused_assets']:exact(x)
print(json.dumps(dict(stage='all215_assets_verified')),flush=True)
