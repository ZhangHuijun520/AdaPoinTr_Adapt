import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__110__random_1_labels.npz', 'bytes': 73150, 'sha256': '723d9dba92c18b21a7244f06a5b0a436af4702d97b5d426d614f4f2eddad647b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__110__random_2_labels.npz', 'bytes': 78332, 'sha256': 'ade2e80f4a413e8ca2c3d5436e2011146379944ad55ca66a0cac04685648eb18', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__111__bilateral_labels.npz', 'bytes': 77558, 'sha256': '33ff3b3a2afe5c8e9979720b82821779ff4215e7ce302ed428509453e3a2a244', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__111__frontoorbital_labels.npz', 'bytes': 71973, 'sha256': '29a1cd04d7e32c9e064b3604b60b3f6012990e10f343540c4174449696865c72', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__111__parietotemporal_labels.npz', 'bytes': 77460, 'sha256': 'cad53dd685cf2224e398ed61dfb373e2901a655ba493e70cf213d425ab1ffeaa', 'kind': 'installed'}];out=[]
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
