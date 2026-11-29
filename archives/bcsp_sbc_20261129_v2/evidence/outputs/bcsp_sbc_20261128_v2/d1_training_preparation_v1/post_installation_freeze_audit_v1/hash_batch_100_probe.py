import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__frontoorbital_labels.npz', 'bytes': 70580, 'sha256': 'd3055222a889d7e682b88b1db5d627e7ffbd308731ea5954e8fc575f5fab44c3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__parietotemporal_labels.npz', 'bytes': 73032, 'sha256': 'e6c0058bf22b24d9e56d291f047b00c22df6516e29b7f1005eb6d0f852089b16', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__random_1_labels.npz', 'bytes': 78500, 'sha256': 'ea8da99a134e5ed68a52f440407822ec4e637c66dcbfc745845f43d09b4591b2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__random_2_labels.npz', 'bytes': 76353, 'sha256': '4736f41274a4be4092c8098a5f239a6ac47873850b05a0de28e2108bdd3ec056', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__bilateral_labels.npz', 'bytes': 78157, 'sha256': '102540ceff1d2ab5f6ba86d1acc50becef99da236627b1ad146d18cc9500eb3f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__frontoorbital_labels.npz', 'bytes': 71774, 'sha256': '277acb08698d746e8d618f33728a7651f0cf01b85d89ddb9292ebe02de8c3da1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__parietotemporal_labels.npz', 'bytes': 74516, 'sha256': 'fd5c7923183d1f26afb155fe2e2040ec6b4344e1b1e669861be956d60a08414a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__random_1_labels.npz', 'bytes': 75667, 'sha256': '917112fccb79ce54af2b8afbb21a80d9612d24420e0b43a9f5c62c12b86eab0d', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
