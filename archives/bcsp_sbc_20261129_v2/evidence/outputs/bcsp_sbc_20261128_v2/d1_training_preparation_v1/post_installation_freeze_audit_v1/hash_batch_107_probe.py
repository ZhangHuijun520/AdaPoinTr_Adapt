import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__063__parietotemporal_labels.npz', 'bytes': 75320, 'sha256': '383fbac5e23bab64d4af151ca614b8fb34fc7e4316c75b6e7b5538c70776d896', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__063__random_1_labels.npz', 'bytes': 71319, 'sha256': 'be1079abb052baaec5de8607d6bf89cfd653f47a8fe649dfdf7959e2aca691f6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__063__random_2_labels.npz', 'bytes': 73593, 'sha256': '37754af2a52a81e0cc9d4d1c9c878975d7328e96fcb7eb35216a1a80bc9c2a2a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__bilateral_labels.npz', 'bytes': 73262, 'sha256': 'a4df00e14a7966e04d8914e0a39af1307fdb830d3fcaeada09e1027c43cf9605', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__frontoorbital_labels.npz', 'bytes': 70157, 'sha256': '84c2417e6a540dd96df28ee7dbafa8540ad3636f7c4a6ca52fca20e9c8e5ba92', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__parietotemporal_labels.npz', 'bytes': 77167, 'sha256': 'd2ab843578238fcb83a678caff40c9018988387d4461b19a63a06b5e004b4273', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__random_1_labels.npz', 'bytes': 73147, 'sha256': 'e03e4d58503e9e297fc2b5d6f69168f335065c63bcc85b40d58a1eb29acb4803', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__066__random_2_labels.npz', 'bytes': 76012, 'sha256': 'a255898daf9e24462371ad422c228ad749b1f6ee101729f52f98bfe2e2f32629', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
