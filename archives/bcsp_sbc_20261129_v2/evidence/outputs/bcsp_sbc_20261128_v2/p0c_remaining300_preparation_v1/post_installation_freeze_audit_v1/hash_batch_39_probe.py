import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__random_1_labels.npz', 'bytes': 78458, 'sha256': 'f40bd09702ebe03eca4a75d1d59994f0df639a0e255cb895c5bac51b931662e7', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__random_2_labels.npz', 'bytes': 75693, 'sha256': '9ea7dc867b2fd74b3f8cdc548060471b24a52ed7e32933644c0ad80b87fe3e42', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__075__bilateral_labels.npz', 'bytes': 77788, 'sha256': 'bef29d44d9522dafd8ccdeaa38c133e3327b56cbd8219ae3fb40c03a65e618e7', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__075__frontoorbital_labels.npz', 'bytes': 71154, 'sha256': 'd8da31800bc24d230f56ccbfcdaa8321b15e36d7c155c2ec5e7f22be00dfb78b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__075__parietotemporal_labels.npz', 'bytes': 76603, 'sha256': '8e840e142b6e0816a0d6b8b9aa07ad3d94aceb9a989e24c9ed8d3aace20883c1', 'kind': 'installed'}];out=[]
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
