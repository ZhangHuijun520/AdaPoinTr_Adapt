import os,sys,socket,json,hashlib,tarfile,io,stat,subprocess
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
p=clean('/home/jovyan/SBC_P0b_pilot15_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==1148395 and sha(p)=='d6439be4d719e9ee8051eff2cb706780ee8961c82030c9ef694b847ea215ac12'
for suffix,digest in [('.sha256', 'fae2f5bdfece3e5003a4bcf5328dd78c7ec5b868b32c4fed063de89f6f867b4b'), ('.size', '59ece069f944393943c68b34af00e1a90d7fbdc47118cb0f530b5877627bbf09')]:
 assert sha(clean(str(p)+suffix))==digest
data={}
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in data and len(data)<21 and m.size<=131072
  data[m.name]=tar.extractfile(m).read(m.size+1);assert len(data[m.name])==m.size
assert len(data)==21
raw=data['SBC_P0b_pilot15_execution_request_mt93wz_v1.json'];assert hashlib.sha256(raw).hexdigest()=='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=list(q['bindings'].values())+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f')]
assert len(files)==21 and {str(PurePosixPath(x['path']).relative_to(root)) for x in files}==set(data)
for x in files:
 b=data[str(PurePosixPath(x['path']).relative_to(root))];assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']

for parent in (root.parent,clean(q['output']).parent):
 assert parent.resolve(strict=True)==parent and parent.is_dir() and os.access(parent,os.W_OK|os.X_OK)
for target in [root,root/'labels',clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:
 assert not os.path.lexists(target),str(target)
os.mkdir(root,0o755);os.mkdir(root/'labels',0o755)
for x in files:
 target=clean(x['path']);assert target.parent.resolve(strict=True)==target.parent
 b=data[str(PurePosixPath(target).relative_to(root))]
 fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 exact(x)
actual={str(x.relative_to(root)) for x in root.rglob('*') if x.is_file()}
assert actual==set(data) and {str(x.relative_to(root)) for x in root.rglob('*') if x.is_dir()}=={'labels'}
print(json.dumps(dict(status='NO_OVERWRITE_INSTALLATION_COMPLETE',files=len(files),directories=2,assets_verified=len(refs),request_sha256='69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f',installed=files,model_calls=0)),flush=True)
