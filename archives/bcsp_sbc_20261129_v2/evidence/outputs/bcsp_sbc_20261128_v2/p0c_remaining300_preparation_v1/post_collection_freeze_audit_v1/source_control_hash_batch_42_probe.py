import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__078__random_1_labels.npz', 'bytes': 78809, 'sha256': 'f1045c4bb38012c091eb4b7d53dceba95b967d4cb5d25cb8145b434e3e2acc88'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__078__random_2_labels.npz', 'bytes': 76098, 'sha256': '6b323e8e65b1ae1b24d0e5d36d424c06aec1ac1e5b809f7784f819c9230d0968'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__080__bilateral_labels.npz', 'bytes': 73744, 'sha256': '3ec1d71ccce2f18daf180a0a0cac6ac702b79c11fed96337342e81c427a4e55f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__080__frontoorbital_labels.npz', 'bytes': 72586, 'sha256': 'dca20c39a9c44309c4b3450f0fcd8eda1d1cc535a119e97279ce44d95b1427b6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__080__parietotemporal_labels.npz', 'bytes': 76778, 'sha256': '3c7367fbdc8642fd6928c9aa09c0667f5a37d1b052dc7bfd5a32b9c8e70a316a'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
