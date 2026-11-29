import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__random_1_labels.npz', 'bytes': 77369, 'sha256': 'e595df65691287e3859e36bc23486b9afd2a30489ba225d703f363abd07389c0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__random_2_labels.npz', 'bytes': 76660, 'sha256': '2af2252470d0f946f28bc48018f8e65a13c57059ee59ac30d6ee58fab726fd59'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__053__bilateral_labels.npz', 'bytes': 74105, 'sha256': '99a81f6b9060fe28a040dd8ee2f310c48e0fba2213dc2e1d568ccbd0010302a9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__053__frontoorbital_labels.npz', 'bytes': 69613, 'sha256': '81ff36c7f4b3150861b83bddd744224dbfbfbd711a1d0bba12dbfbd31d88ef1a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__053__parietotemporal_labels.npz', 'bytes': 74214, 'sha256': '73ce6f6886d46d5c6d29648fcb5c0c36095cffdef5f7ad1c5cef166573542c42'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
