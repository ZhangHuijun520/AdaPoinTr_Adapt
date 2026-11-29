import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__002__frontoorbital_labels.npz', 'bytes': 71775, 'sha256': 'f92443fa696a7c153bea625c0106e695ebeb92113687c3b50dd426324042e4e1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__002__parietotemporal_labels.npz', 'bytes': 75433, 'sha256': 'f23ae6bd25a11605bbb5819a1e848283cdbbf16baa19eb0d97533b3ca304d95d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__002__random_1_labels.npz', 'bytes': 75699, 'sha256': '5a6ae1bd05c5807f086e933425915a285709b024221923284b2dee609690774d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__002__random_2_labels.npz', 'bytes': 78530, 'sha256': '69d9a630c7c6b00294e640cadcb1f25298b3a3ae5b3d70771adb3c5385f1f8c7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__003__bilateral_labels.npz', 'bytes': 74550, 'sha256': '63f687116af7c37c2c694e28f32dbb1305c9faf4f54b96dc3731aa41d923da9e'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
