import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__random_1_labels.npz', 'bytes': 79144, 'sha256': '9eb99f89884fa37a4ef3f0b46d7d2e4860fa389323ce2bce07da4e612969cbf0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__random_2_labels.npz', 'bytes': 77698, 'sha256': '7582e3d72630cb86b00b3e523a0cceb6b16e0c4461f5a7d043bbe01e37665918'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__bilateral_labels.npz', 'bytes': 77263, 'sha256': '7026317c14b126b8fee86b170990ebc257261ee0c25ccd50efce9f437f0819f2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__frontoorbital_labels.npz', 'bytes': 72464, 'sha256': '2c53e4b0736b3eee88426ab4bb71d20574e47d7a059fe8d51393596376a3055e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__parietotemporal_labels.npz', 'bytes': 75927, 'sha256': '7df7868bb20acf789bad20a1d5476ef1419a1f2fc27207c77e12372534b536a1'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
