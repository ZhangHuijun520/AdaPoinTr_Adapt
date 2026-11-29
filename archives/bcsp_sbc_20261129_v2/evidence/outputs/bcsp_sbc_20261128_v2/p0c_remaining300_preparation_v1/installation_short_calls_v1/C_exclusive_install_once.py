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
p=clean('/home/jovyan/SBC_P0c_remaining300_mt93wz_transport_v1.tar.gz');assert p.stat().st_size==22469957 and sha(p)=='6d63aae4bfcbf3235242ef293ece7ea0e1a2c397f5d08f0caa8c6185bd874983'
for suffix,digest in [('.sha256', '42b2f2dab7a9eb440f704e41a8eef854d0cdcdb9077c788b77611648b7b7171f'), ('.size', '7ede3edeb476743c51f616e1900e74477229e8ab49b3c5072652413d1537d80c')]:
 assert sha(clean(str(p)+suffix))==digest
data={}
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in data and len(data)<303 and m.size<=2097152
  data[m.name]=tar.extractfile(m).read(m.size+1);assert len(data[m.name])==m.size
assert len(data)==303
raw=data['SBC_P0c_remaining300_execution_request_mt93wz_v1.json'];assert hashlib.sha256(raw).hexdigest()=='ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7'
q=json.loads(raw);i=q['identity'];r=q['resources'];root=clean(q['install_root'])
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==(i['hostname'],i['uid'],i['python_realpath'],i['python_version'])
files=[q['bindings'][k] for k in ('worker','capture')]+[c['labels'] for c in q['cases']]+[dict(path=q['control_paths'][0],bytes=len(raw),sha256='ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7')]
assert len(files)==303 and {str(PurePosixPath(x['path']).relative_to(root)) for x in files}==set(data)
for x in files:
 b=data[str(PurePosixPath(x['path']).relative_to(root))];assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']

for parent in (root.parent,clean(q['output']).parent):
 assert parent.resolve(strict=True)==parent and parent.is_dir() and os.access(parent,os.W_OK|os.X_OK)
for target in [root,root/'labels',clean(q['output'])]+[clean(x['path']) for x in files]+[clean(x) for x in q['control_paths'][1:]]:
 assert not os.path.lexists(target)
os.mkdir(root,0o755);os.mkdir(root/'labels',0o755)
for x in files:
 target=clean(x['path']);assert target.parent.resolve(strict=True)==target.parent
 b=data[str(PurePosixPath(target).relative_to(root))]
 fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 exact(x)
a={str(x.relative_to(root)) for x in root.rglob('*') if x.is_file()}
assert a==set(data) and {str(x.relative_to(root)) for x in root.rglob('*') if x.is_dir()}=={'labels'}
print(json.dumps([303,2,'ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7']))
