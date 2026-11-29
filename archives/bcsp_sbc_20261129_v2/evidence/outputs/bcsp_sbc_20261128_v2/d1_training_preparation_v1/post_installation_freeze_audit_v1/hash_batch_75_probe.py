import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__099__random_1.npz', 'bytes': 504017, 'sha256': 'eefc79552c6ba1543305e6cae3cc0af6e1df920711ff551df3cddb1d450c2ee1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__099__random_2.npz', 'bytes': 498636, 'sha256': '1e621f066b929ec6b9a8040aa162fd4614bd2f42162512957cd16590b912a2c6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__102__bilateral.npz', 'bytes': 502534, 'sha256': 'abcc9a1b09c8532da2eb7ccb3a3b223baa972bc20be7a21ebdb65ee4ecdc9fd5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__102__frontoorbital.npz', 'bytes': 503165, 'sha256': '188366f652daf4d41e9a388b2ab5fa3139317106389d2565765e9e982f2bae5f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__102__parietotemporal.npz', 'bytes': 503974, 'sha256': '7c39c1d04ec91505c29f61a70a24b8f53a9c60d34ab8f94c8a957a3f131ff93d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__102__random_1.npz', 'bytes': 505195, 'sha256': '7fb5107cb6ddba48a5393f11796b9cf3d376354931e1833431f5f12d521edd3f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__102__random_2.npz', 'bytes': 504601, 'sha256': '185630b7aac39ce92035c26d1f413b90c8592b13577f4cb35b8f3adb5ae843be', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__105__bilateral.npz', 'bytes': 504487, 'sha256': '113a7c58d2c989d330610bf0ebdc079b641104c468e3de07396648c80de58bd9', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
