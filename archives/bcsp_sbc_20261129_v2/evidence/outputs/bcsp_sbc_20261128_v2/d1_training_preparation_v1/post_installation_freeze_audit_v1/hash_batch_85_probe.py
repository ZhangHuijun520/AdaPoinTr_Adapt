import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__009__frontoorbital_labels.npz', 'bytes': 72479, 'sha256': 'f8d97b9db603544edf9d49245323acf95d9e7d9b64b367a67c45b3483a7eb174', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__012__parietotemporal_labels.npz', 'bytes': 74592, 'sha256': '0d4ce6ff4772b59a309953c624584c74e634ebd65a2d03fe1e127d96d95e8b9c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__013__parietotemporal_labels.npz', 'bytes': 72251, 'sha256': 'c9775f8171daa0424098f5f95760ac198a251e2f34d8b0469f9f0787b272a01f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__017__parietotemporal_labels.npz', 'bytes': 76562, 'sha256': '63c155d1e82e6a45f2deed242dfb7875565a25ef0607b9d7f2e26f2680c0a263', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__018__random_1_labels.npz', 'bytes': 77079, 'sha256': '345519d8ee924ce191cd007ac9feff1fb247fb8ac481b356abf1e8a0150a64c9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__019__random_1_labels.npz', 'bytes': 76817, 'sha256': '3100c01228df113ae7f2152e38615f9b88c0bf6e9130250e74ce5079217245a7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__021__random_1_labels.npz', 'bytes': 77146, 'sha256': '34350cc4760786effea485d4cc6908bcd096fffd85bc718ddde53fac30ca5991', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__023__random_2_labels.npz', 'bytes': 78381, 'sha256': '782549f03e98e41547324e6583220dd13f2d3b8dcb0b61f1be9e8c72596e2932', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
