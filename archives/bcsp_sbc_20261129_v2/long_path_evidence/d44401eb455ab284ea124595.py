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
p=clean('/home/jovyan/SBC_NRHBS_D_native525_vtsubp_transport_v2.tar.gz');assert p.stat().st_size==44698 and sha(p)=='46302eaa4aceb9170b935771b4601198c4af8d10db4b706c4953ef552e48eac9'
for suffix,digest in [('.sha256', '2bf11b1b3b4dcdf0543335012b0049259a3bb86b47da25d4ab9956ba67541773'), ('.size', '956fffad97c725ff9a530b7d6fd7af122d6747212e040c8bc3ccab0113917d06')]:
 assert sha(clean(str(p)+suffix))==digest
data={}
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in data and len(data)<4 and m.size<=2097152
  data[m.name]=tar.extractfile(m).read(m.size+1);assert len(data[m.name])==m.size
assert len(data)==4
raw=data['SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json'];assert hashlib.sha256(raw).hexdigest()=='9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256='9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0')]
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
print(json.dumps([4,1,'9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0']))
