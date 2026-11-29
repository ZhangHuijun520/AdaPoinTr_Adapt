import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__085__random_2_labels.npz', 'bytes': 76474, 'sha256': 'db2a73f4377b2484e280f5766d9ae069e21459530fab1d281436e6fa40d086b6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__089__bilateral_labels.npz', 'bytes': 78370, 'sha256': 'b8e13afb6d3a55b4b234698279c713a2e8c5e79ed308d938fdf047da7cdabd12', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__089__frontoorbital_labels.npz', 'bytes': 70646, 'sha256': 'c04a8b1cb0916d18a1b238ba0639a7427f2b959ead68229c145ca235a94c7938', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__089__parietotemporal_labels.npz', 'bytes': 76862, 'sha256': 'd460c302573ff53415847b2e98e8adffbe77b0460bf1a6aeb65657a1f00fb3cf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__089__random_1_labels.npz', 'bytes': 77231, 'sha256': 'c00ed53e3d9cfa379b743b9f78c4a3dccdcc60a5d5cc06b54e3c4e164860ce9b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__089__random_2_labels.npz', 'bytes': 78566, 'sha256': 'ab5badd21d2d01d1005f63d7be40b6ad4b1c62760ecddfd9bb62310080b18f14', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__091__bilateral_labels.npz', 'bytes': 75670, 'sha256': '7d0eb9e356d16cff60bd159226aa45c4c84aef5652608a1ae3a76e5ce6ce0a7f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__091__frontoorbital_labels.npz', 'bytes': 71721, 'sha256': '367e464c5811b6a0f7493bc119cd29c9b0bf4abc10b76186c6e43ac248c5ccfb', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
