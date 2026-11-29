import hashlib,json,os,socket,tarfile
from pathlib import Path,PurePosixPath
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0', 1000)
p=Path('/home/jovyan/SBC_NRHBS_C_native525_vtsubp_transport_v1.tar.gz')
assert p.resolve(strict=True)==p and p.is_file() and not p.is_symlink()
raw=p.read_bytes()
assert len(raw)==42269 and hashlib.sha256(raw).hexdigest()=='39e6f42e385767d12fbd98da50a92606130d766f03c7c1b7b358e6ed4f2209b3'
checks=[]
for suffix in ('.sha256','.size'):
 c=Path(str(p)+suffix);assert c.resolve(strict=True)==c and c.is_file() and not c.is_symlink() and c.stat().st_size<512
 b=c.read_bytes();checks.append(dict(suffix=suffix,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
members=[];total=0;seen=set()
with tarfile.open(p,'r:gz') as tar:
 for m in tar:
  n=PurePosixPath(m.name)
  assert m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts
  assert n.as_posix()==m.name and m.name not in seen and len(seen)<4 and 0<=m.size<=2097152
  seen.add(m.name);total+=m.size;assert total<=221509
  f=tar.extractfile(m);b=f.read(m.size+1);assert len(b)==m.size
  members.append(dict(member=m.name,bytes=m.size,sha256=hashlib.sha256(b).hexdigest()))
assert len(members)==4 and total==221509
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),upload_bytes=len(raw),upload_sha256=hashlib.sha256(raw).hexdigest(),checksums=checks,members=members,payload_bytes=total)))
