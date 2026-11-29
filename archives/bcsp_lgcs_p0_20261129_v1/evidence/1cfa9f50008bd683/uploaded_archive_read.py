import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,tarfile
p=Path('/home/jovyan/LGCS_P0_first2_native6_iu955s_transport_v1.tar.gz');a=p.stat();assert p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents))
h=hashlib.sha256(p.read_bytes()).hexdigest()
checksum=Path(str(p)+'.sha256').read_text(encoding='ascii');sp=Path(str(p)+'.size');size=sp.read_text(encoding='ascii') if sp.is_file() else None
files=[]
with tarfile.open(p,'r:gz') as t:
 members=t.getmembers();assert len(members)==11 and len({x.name for x in members})==11
 for x in members:
  assert x.isfile() and not x.issym() and not x.islnk() and not x.name.startswith('/') and '..' not in Path(x.name).parts
  assert x.size<=2000000
  b=t.extractfile(x).read();files.append(dict(member=x.name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
b=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns)
print(json.dumps(dict(path=str(p),bytes=b.st_size,sha256=h,checksum_text=checksum,size_text=size,files=files,extracted=False)))
