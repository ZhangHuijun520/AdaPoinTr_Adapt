import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__random_1_labels.npz', 'bytes': 79144, 'sha256': '9eb99f89884fa37a4ef3f0b46d7d2e4860fa389323ce2bce07da4e612969cbf0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__random_2_labels.npz', 'bytes': 77698, 'sha256': '7582e3d72630cb86b00b3e523a0cceb6b16e0c4461f5a7d043bbe01e37665918', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__bilateral_labels.npz', 'bytes': 77263, 'sha256': '7026317c14b126b8fee86b170990ebc257261ee0c25ccd50efce9f437f0819f2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__frontoorbital_labels.npz', 'bytes': 72464, 'sha256': '2c53e4b0736b3eee88426ab4bb71d20574e47d7a059fe8d51393596376a3055e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__parietotemporal_labels.npz', 'bytes': 75927, 'sha256': '7df7868bb20acf789bad20a1d5476ef1419a1f2fc27207c77e12372534b536a1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__random_1_labels.npz', 'bytes': 76671, 'sha256': '02dda81000529eb737ebf63992e4e4143e9c5951e85fdd6848fa7a753f944b49', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__random_2_labels.npz', 'bytes': 77077, 'sha256': '22b4080ebc0038e1fa340bf3ab77f8873d10bd9285f3ee19ef7de1dd92c48206', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__bilateral_labels.npz', 'bytes': 77725, 'sha256': '3d14fb85c3265ec1e8407bbf1c7f26d90d0f37c2c21a577005b0870855b09cee', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
