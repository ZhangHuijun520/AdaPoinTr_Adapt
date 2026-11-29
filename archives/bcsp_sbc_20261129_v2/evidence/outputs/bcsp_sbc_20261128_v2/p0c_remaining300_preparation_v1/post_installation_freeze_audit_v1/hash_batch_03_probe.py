import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__003__parietotemporal_labels.npz', 'bytes': 76047, 'sha256': 'e6b4bdac7583e8867a1e1dd13709a5fffd8c00165ba0251d29462bb26ba1b0f9', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__003__random_1_labels.npz', 'bytes': 76847, 'sha256': '826954ad3b452966320573634d1713f0d3a4891dfda34252a768ddb93a6152bb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__003__random_2_labels.npz', 'bytes': 77011, 'sha256': 'e68d02cfa84dba8d19c972ee311ac5ecfdbf6299077841628556132e3ff5219e', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__006__bilateral_labels.npz', 'bytes': 75669, 'sha256': '3d1d94b99a6f48e5254875dfa0c567bc8eca5f217e46d94a3092daeaeb486f0f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__006__parietotemporal_labels.npz', 'bytes': 76504, 'sha256': '04abee7b72ce637968524f191859e917301117f3aaa4c85b22dd1a179050fd88', 'kind': 'installed'}];out=[]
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
