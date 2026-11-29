import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__000__bilateral_labels.npz', 'bytes': 76134, 'sha256': 'fabede6e1e970e151f983e3ad17951668fff8e3f49f5399c801bcc4e4b0759a5', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__001__bilateral_labels.npz', 'bytes': 75386, 'sha256': '2c08c6ec4adffd762d8259510cd26a145625f89c33b142d7d6646db7cede76d8', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__002__bilateral_labels.npz', 'bytes': 78781, 'sha256': 'f14dfb97f180f8aca53d88b7682ceb3432a5498096d7491aaf7f2202f4cfbc5f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__003__frontoorbital_labels.npz', 'bytes': 73535, 'sha256': '556aec4a7dc93dae85489f9e87a3a688abc2d193416cf1bb5e26b6906792201b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__006__frontoorbital_labels.npz', 'bytes': 70100, 'sha256': '476780f860acdc0f7146c68c1b5a940c417772ad342b13aaa57e8c7f31933f70', 'kind': 'installed'}];out=[]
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
