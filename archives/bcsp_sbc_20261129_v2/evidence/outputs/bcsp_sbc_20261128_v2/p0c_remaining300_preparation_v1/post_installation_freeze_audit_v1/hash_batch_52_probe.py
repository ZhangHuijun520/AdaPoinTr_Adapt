import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__099__random_1_labels.npz', 'bytes': 73318, 'sha256': 'ebcf10a181b604ac310e09e8820994440fa4588fec251ce744b5f58c2cd1d7e9', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__099__random_2_labels.npz', 'bytes': 74273, 'sha256': '3670d8a4d4b47f2715737ac0729eba447039b25ee36d43dc2499b6b3f7827d9e', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__bilateral_labels.npz', 'bytes': 76205, 'sha256': 'f39744800383ebbddbe52b9284d7606c21e7dbf4fb57338f389edaf0003d99fb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__frontoorbital_labels.npz', 'bytes': 73945, 'sha256': '824fb319c05349efbc9ebbe8d5e9b48655e39ca3b0539a3619aa498c0184f0b9', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__parietotemporal_labels.npz', 'bytes': 77791, 'sha256': '9219d1bcf2c9e8d7f69615212c5404bb7f0d4c578c1b5e293846b3d522327427', 'kind': 'installed'}];out=[]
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
