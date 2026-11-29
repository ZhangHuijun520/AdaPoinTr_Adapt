import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__063__random_1_labels.npz', 'bytes': 71319, 'sha256': 'be1079abb052baaec5de8607d6bf89cfd653f47a8fe649dfdf7959e2aca691f6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__063__random_2_labels.npz', 'bytes': 73593, 'sha256': '37754af2a52a81e0cc9d4d1c9c878975d7328e96fcb7eb35216a1a80bc9c2a2a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__bilateral_labels.npz', 'bytes': 73262, 'sha256': 'a4df00e14a7966e04d8914e0a39af1307fdb830d3fcaeada09e1027c43cf9605'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__frontoorbital_labels.npz', 'bytes': 70157, 'sha256': '84c2417e6a540dd96df28ee7dbafa8540ad3636f7c4a6ca52fca20e9c8e5ba92'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__parietotemporal_labels.npz', 'bytes': 77167, 'sha256': 'd2ab843578238fcb83a678caff40c9018988387d4461b19a63a06b5e004b4273'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
