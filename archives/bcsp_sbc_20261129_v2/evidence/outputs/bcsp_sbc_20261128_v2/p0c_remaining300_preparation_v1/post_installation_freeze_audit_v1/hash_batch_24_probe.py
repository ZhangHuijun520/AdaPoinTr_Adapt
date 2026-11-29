import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__random_1_labels.npz', 'bytes': 76403, 'sha256': '5b96339b838ad81c7422cf7a947958a5cf1e161341f1a7ec736837ec48c1d8bf', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__random_2_labels.npz', 'bytes': 76261, 'sha256': '86c118ed423efe143880bc8b0a32a75239736bfdcb50ba9702f9346133e86f11', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__bilateral_labels.npz', 'bytes': 76822, 'sha256': '7da66ee90c2daa32a57d444d52c8c0f2e9eb681d8eb972b5de7b33b484828d04', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__frontoorbital_labels.npz', 'bytes': 73791, 'sha256': 'fcbe6848e4395baa639d274d19e981bbf86ea36f7c1a187a82f135862dcc38b4', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__parietotemporal_labels.npz', 'bytes': 74873, 'sha256': '2375a1e3241bef50108618dfd43406c9b95907911c54117504d1150a2c5bc6ca', 'kind': 'installed'}];out=[]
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
