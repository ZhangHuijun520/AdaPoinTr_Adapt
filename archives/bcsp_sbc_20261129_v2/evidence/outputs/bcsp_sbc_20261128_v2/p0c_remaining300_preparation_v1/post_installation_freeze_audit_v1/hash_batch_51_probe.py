import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__094__random_1_labels.npz', 'bytes': 73017, 'sha256': '1774958ad0dabfa839c5a9d5ddd39ce127497e9e235a394012005db3b601231d', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__094__random_2_labels.npz', 'bytes': 73297, 'sha256': '64f9296478ff1e8f9f1a2dee0452e0244e2b55b1e8d38221a6118be45d8a7e9b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__099__bilateral_labels.npz', 'bytes': 78078, 'sha256': '0354872aca620e4b3c8f296eafd3d822804b5c1f05b1861ad444adacc2c0e559', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__099__frontoorbital_labels.npz', 'bytes': 70215, 'sha256': '72c452f81f296ccb76be1bb5ce1bb2bdc0efe3a3ddc13187aaa47c38dfee9700', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__099__parietotemporal_labels.npz', 'bytes': 72553, 'sha256': 'a8d49e6927e289e3b5d60f9127d47d4cca47977c52e3fe44ebd51c3cd527da9a', 'kind': 'installed'}];out=[]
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
