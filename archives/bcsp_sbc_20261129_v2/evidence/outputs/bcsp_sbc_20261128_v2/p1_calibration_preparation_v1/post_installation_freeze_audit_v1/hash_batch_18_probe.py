import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__002__bilateral_labels.npz', 'bytes': 78781, 'sha256': 'f14dfb97f180f8aca53d88b7682ceb3432a5498096d7491aaf7f2202f4cfbc5f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__003__frontoorbital_labels.npz', 'bytes': 73535, 'sha256': '556aec4a7dc93dae85489f9e87a3a688abc2d193416cf1bb5e26b6906792201b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__006__frontoorbital_labels.npz', 'bytes': 70100, 'sha256': '476780f860acdc0f7146c68c1b5a940c417772ad342b13aaa57e8c7f31933f70', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__009__frontoorbital_labels.npz', 'bytes': 72479, 'sha256': 'f8d97b9db603544edf9d49245323acf95d9e7d9b64b367a67c45b3483a7eb174', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__012__parietotemporal_labels.npz', 'bytes': 74592, 'sha256': '0d4ce6ff4772b59a309953c624584c74e634ebd65a2d03fe1e127d96d95e8b9c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__013__parietotemporal_labels.npz', 'bytes': 72251, 'sha256': 'c9775f8171daa0424098f5f95760ac198a251e2f34d8b0469f9f0787b272a01f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__017__parietotemporal_labels.npz', 'bytes': 76562, 'sha256': '63c155d1e82e6a45f2deed242dfb7875565a25ef0607b9d7f2e26f2680c0a263', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__018__random_1_labels.npz', 'bytes': 77079, 'sha256': '345519d8ee924ce191cd007ac9feff1fb247fb8ac481b356abf1e8a0150a64c9', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
