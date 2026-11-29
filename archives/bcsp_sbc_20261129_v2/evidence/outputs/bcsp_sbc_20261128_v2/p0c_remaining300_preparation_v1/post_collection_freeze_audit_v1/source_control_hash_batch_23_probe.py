import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__random_1_labels.npz', 'bytes': 75667, 'sha256': '917112fccb79ce54af2b8afbb21a80d9612d24420e0b43a9f5c62c12b86eab0d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__random_2_labels.npz', 'bytes': 77331, 'sha256': 'f05ce4de42efe00e63a89602991ff40ce972fadc8cbdf76d29e70db6c2b83754'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__bilateral_labels.npz', 'bytes': 74678, 'sha256': '6f23b1f9505f7a1152adc0dbb939a75a57e082e2850b50f51abeb05bfdf4986c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__frontoorbital_labels.npz', 'bytes': 71448, 'sha256': '0c8175a3f2946d530b5541c05222aaa02f193b7736714938d9e6bfc83158cad0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__parietotemporal_labels.npz', 'bytes': 72393, 'sha256': '35051c44ebb144f014e490748dc8e844102925579969a80ef828b59ce1a0c454'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
