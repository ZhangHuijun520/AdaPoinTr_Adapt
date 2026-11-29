import os,sys,socket,json,hashlib,tarfile
from pathlib import Path,PurePosixPath
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts
 assert not any(x.is_symlink() for x in (p,*p.parents))
 return p
def sha(p):
 s=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):s.update(b)
 return s.hexdigest()
def exact(r):
 p=clean(r['path']);assert p.is_file() and p.stat().st_size==r['bytes'] and sha(p)==r['sha256']
 return p
p=clean('/home/jovyan/SBC_NRHBS_D_native525_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==43025 and sha(p)=='87a968cc5fb3091bcd030f1a57cd226b04eb823bcd78404de6e41d97a5d4c5da'
for suffix,digest in [('.sha256', 'de3453149cec00ffd0f270c76a632ef57599423ec85df283c73dd8118817b988'), ('.size', '0fe1404e8e763a953150f85e27d5c2a3fd6e5ec15ead4d8ec00a6e225c83e9c2')]:
 assert sha(clean(str(p)+suffix))==digest
data={}
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in data and len(data)<4 and m.size<=2097152
  data[m.name]=tar.extractfile(m).read(m.size+1);assert len(data[m.name])==m.size
assert len(data)==4
raw=data['SBC_NRHBS_D_native525_execution_request_mt93wz_v1.json'];assert hashlib.sha256(raw).hexdigest()=='6314c57107e9df25b4956ab6fee3ee1e842f655b133953ec5033c96674d135a1'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256='6314c57107e9df25b4956ab6fee3ee1e842f655b133953ec5033c96674d135a1')]
assert len(files)==4 and {str(PurePosixPath(x['path']).relative_to(root)) for x in files}==set(data)
for x in files:
 b=data[str(PurePosixPath(x['path']).relative_to(root))];assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']

for parent in (root.parent,clean(q['output']).parent):
 assert parent.resolve(strict=True)==parent and parent.is_dir() and os.access(parent,os.W_OK|os.X_OK)
for target in [root,clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:
 assert not os.path.lexists(target)
os.mkdir(root,0o755)
for x in files:
 target=clean(x['path']);assert target.parent.resolve(strict=True)==target.parent
 b=data[str(PurePosixPath(target).relative_to(root))]
 fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 exact(x)
a={str(x.relative_to(root)) for x in root.rglob('*') if x.is_file()}
assert a==set(data) and {str(x.relative_to(root)) for x in root.rglob('*') if x.is_dir()}==set()
print(json.dumps([4,1,'6314c57107e9df25b4956ab6fee3ee1e842f655b133953ec5033c96674d135a1']))
