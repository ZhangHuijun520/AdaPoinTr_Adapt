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
p=clean('/home/jovyan/SBC_P1_pcap_continuation_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==30359 and sha(p)=='95a357475e4afd743137ae897dda6c6e86ab9fe2a2a65d735dd692e4815477da'
for suffix,digest in [('.sha256', 'e92cb18107654ffc5144619031509523fccaf9eb90b9af0c0ab8720be62fdb21'), ('.size', '7ccd87cd22ab3b0819571e689e0a34c03c8a0e456507f4b3d196b430d34ef21a')]:
 assert sha(clean(str(p)+suffix))==digest

with tarfile.open(p,'r:gz') as t:
 raw=t.extractfile('SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json').read(2097153)
assert hashlib.sha256(raw).hexdigest()=='3e875892714b6fef8beb15e7f153c48c69251da56d53a4c3fe63a5a8191186eb'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
assert len(q['reused_assets'])==94
for x in q['reused_assets']:exact(x)
print(json.dumps(dict(stage='all94_assets_verified')),flush=True)
