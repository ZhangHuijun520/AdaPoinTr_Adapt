import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__random_1_labels.npz', 'bytes': 78500, 'sha256': 'ea8da99a134e5ed68a52f440407822ec4e637c66dcbfc745845f43d09b4591b2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__random_2_labels.npz', 'bytes': 76353, 'sha256': '4736f41274a4be4092c8098a5f239a6ac47873850b05a0de28e2108bdd3ec056'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__bilateral_labels.npz', 'bytes': 78157, 'sha256': '102540ceff1d2ab5f6ba86d1acc50becef99da236627b1ad146d18cc9500eb3f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__frontoorbital_labels.npz', 'bytes': 71774, 'sha256': '277acb08698d746e8d618f33728a7651f0cf01b85d89ddb9292ebe02de8c3da1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__parietotemporal_labels.npz', 'bytes': 74516, 'sha256': 'fd5c7923183d1f26afb155fe2e2040ec6b4344e1b1e669861be956d60a08414a'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
