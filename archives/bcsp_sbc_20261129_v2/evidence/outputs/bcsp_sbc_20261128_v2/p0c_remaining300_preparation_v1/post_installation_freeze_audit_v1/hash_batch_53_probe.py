import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__random_1_labels.npz', 'bytes': 78155, 'sha256': 'ee5eef2d2645a968a72deebdd1c3fb33e55c1a98cec29cf7530189cc853f8566', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__random_2_labels.npz', 'bytes': 75594, 'sha256': '545c85167e47d7a2233c1a7ec0446e1e239c57027e5bb12979328e01a671aea6', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__105__bilateral_labels.npz', 'bytes': 75450, 'sha256': 'a2c8b10fb922668633626aef332799a0b02128e1c68fcd7f6cc166307fdb1211', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__105__frontoorbital_labels.npz', 'bytes': 73273, 'sha256': 'eb9f6ebafa875e4181277e8a7ca107eb034dd725f3f27c9b3cd53496f4eee53c', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__105__parietotemporal_labels.npz', 'bytes': 74410, 'sha256': 'dfb273374b606c44884e028d251f795a22739123af0bdb3cf58faf75e5f00e92', 'kind': 'installed'}];out=[]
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
