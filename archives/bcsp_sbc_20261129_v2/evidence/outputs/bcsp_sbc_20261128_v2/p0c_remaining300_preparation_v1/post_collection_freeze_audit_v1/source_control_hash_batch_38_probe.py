import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__random_1_labels.npz', 'bytes': 77643, 'sha256': 'e0ac2fe8d58e41086f92c564b519eca0fd9564bdab9900860d7c741aa8562aae'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__random_2_labels.npz', 'bytes': 78184, 'sha256': '59c60b26206b8b833cf995d0c060e64126e8fab4c6f9b3f2a682c7f1f9f2657c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__bilateral_labels.npz', 'bytes': 74972, 'sha256': 'a0889bc03a7b10ee727f33746b20c1af96fb8818a4c843748f34fb8adadb241a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__frontoorbital_labels.npz', 'bytes': 71795, 'sha256': '4740c9bf1f1eebb3de7dc04c5d85c54ada27e1416190a7c43f6467c9457dd48c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__parietotemporal_labels.npz', 'bytes': 76417, 'sha256': '6376895d6ab250fc74b83965916b04ab4096e44ec3db3fd451c0e81da6d01a66'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
