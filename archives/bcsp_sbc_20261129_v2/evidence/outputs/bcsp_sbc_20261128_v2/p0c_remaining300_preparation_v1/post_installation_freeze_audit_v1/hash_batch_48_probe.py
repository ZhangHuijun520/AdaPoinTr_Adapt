import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__089__random_1_labels.npz', 'bytes': 77231, 'sha256': 'c00ed53e3d9cfa379b743b9f78c4a3dccdcc60a5d5cc06b54e3c4e164860ce9b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__089__random_2_labels.npz', 'bytes': 78566, 'sha256': 'ab5badd21d2d01d1005f63d7be40b6ad4b1c62760ecddfd9bb62310080b18f14', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__091__bilateral_labels.npz', 'bytes': 75670, 'sha256': '7d0eb9e356d16cff60bd159226aa45c4c84aef5652608a1ae3a76e5ce6ce0a7f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__091__frontoorbital_labels.npz', 'bytes': 71721, 'sha256': '367e464c5811b6a0f7493bc119cd29c9b0bf4abc10b76186c6e43ac248c5ccfb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__091__parietotemporal_labels.npz', 'bytes': 74228, 'sha256': '04f355ec5611a26b0b1f2a566ec2583c0d9e6d2e791d9860ba4c25003ff02af4', 'kind': 'installed'}];out=[]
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
