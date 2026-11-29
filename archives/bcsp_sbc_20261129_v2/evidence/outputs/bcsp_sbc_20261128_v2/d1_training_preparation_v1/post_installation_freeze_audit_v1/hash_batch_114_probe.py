import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__081__random_1_labels.npz', 'bytes': 76921, 'sha256': '1abfe5b8ff6f55bfdc61640d623931ba63915deb4cca944d061998af716f55af', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__081__random_2_labels.npz', 'bytes': 74763, 'sha256': '39c9d27f25dff9d046b9a53e1c7c087c9ac1e25949750f105a99a98e804cb6c6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__082__bilateral_labels.npz', 'bytes': 78092, 'sha256': '85333867f8d0d880556b1f1cf331c8e0c801640c266d45a86698e1bb300b3879', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__082__frontoorbital_labels.npz', 'bytes': 72689, 'sha256': '137125b7a94de30f7ec08de20201b48dbb0fac039165f5ba2b465e141b022a30', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__082__parietotemporal_labels.npz', 'bytes': 73002, 'sha256': '244c264bf557ce2d2b44d24186a65103869dce71e20880eaa0cf4a852262e4c2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__082__random_1_labels.npz', 'bytes': 72497, 'sha256': '582f2dd84e484c8878160a7f18e96896d8f510bcb6bc1317bf4cc5d26a021462', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__082__random_2_labels.npz', 'bytes': 76465, 'sha256': '9f5118271011dd9eac3f9cef188d66e35f95857da6fcb624fbc9c9e28695da8b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__bilateral_labels.npz', 'bytes': 73260, 'sha256': 'e3d0d75f8d56699b71ee50cd8ef311f2b7aac19b72222f32bfe39d15f114835f', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
