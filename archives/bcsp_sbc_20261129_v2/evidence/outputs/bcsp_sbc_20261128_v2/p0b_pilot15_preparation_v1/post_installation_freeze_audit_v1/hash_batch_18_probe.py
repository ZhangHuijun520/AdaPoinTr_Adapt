import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/SBC_P0b_pilot15_mt93wz_transport_v1.tar.gz', 'bytes': 1148395, 'sha256': 'd6439be4d719e9ee8051eff2cb706780ee8961c82030c9ef694b847ea215ac12', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_P0b_pilot15_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 109, 'sha256': 'fae2f5bdfece3e5003a4bcf5328dd78c7ec5b868b32c4fed063de89f6f867b4b', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_P0b_pilot15_mt93wz_transport_v1.tar.gz.size', 'bytes': 8, 'sha256': '59ece069f944393943c68b34af00e1a90d7fbdc47118cb0f530b5877627bbf09', 'kind': 'checksum'}];out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
