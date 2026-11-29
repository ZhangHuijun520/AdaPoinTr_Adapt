import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__071__random_1_labels.npz', 'bytes': 77171, 'sha256': '45f0437cf2ebce83ca077ee3e121fb01c5f784909dcae75935ab1375c6331218', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__071__random_2_labels.npz', 'bytes': 77293, 'sha256': 'b620b2c4dfbb8aa59008d3502d518bcb52a0170a8b939c8b15d42aef86a82319', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__072__bilateral_labels.npz', 'bytes': 78725, 'sha256': 'ae40a1e018b6cb6a8dd8e97d305a41a1d9eef7508f68d9ececb4f4eeeba754ca', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__072__frontoorbital_labels.npz', 'bytes': 72215, 'sha256': 'fad2c9442aac5fdc285113d348a48697160ea98fc277ed9e65abdc326fa78f52', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__072__parietotemporal_labels.npz', 'bytes': 75502, 'sha256': 'd5be11108133e7e1033412030a03297cc73dcd56926c13792817a4497964f327', 'kind': 'installed'}];out=[]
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
