import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/SBC_P1_calibration_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': '2f6bc22238c4808488fdeca3b5d65046624701af7700d7eb9df9270664679354', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/authorization_v1.json', 'bytes': 405, 'sha256': 'a81f301044f68d1a8425009a49119bcb0eb32266eab56399baa69fbdd6b4eefd', 'kind': 'control'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/runtime_v1.json', 'bytes': 228, 'sha256': '500c47c0fae7bba811f5d6780d0d76967293b15b8d5db3b1ac9769b973250b65', 'kind': 'control'}]:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
