import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__113__random_2_8192.npz', 'bytes': 157591, 'sha256': '404694a6614ed0f331aeecac42b71b7ecbd27f8e607238d83efd4fcbe21fb570', 'kind': 'reused'}, {'path': '/home/jovyan/SBC_P0c_remaining300_mt93wz_transport_v1.tar.gz', 'bytes': 22469957, 'sha256': '6d63aae4bfcbf3235242ef293ece7ea0e1a2c397f5d08f0caa8c6185bd874983', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_P0c_remaining300_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 114, 'sha256': '42b2f2dab7a9eb440f704e41a8eef854d0cdcdb9077c788b77611648b7b7171f', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_P0c_remaining300_mt93wz_transport_v1.tar.gz.size', 'bytes': 9, 'sha256': '7ede3edeb476743c51f616e1900e74477229e8ab49b3c5072652413d1537d80c', 'kind': 'checksum'}];out=[]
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
