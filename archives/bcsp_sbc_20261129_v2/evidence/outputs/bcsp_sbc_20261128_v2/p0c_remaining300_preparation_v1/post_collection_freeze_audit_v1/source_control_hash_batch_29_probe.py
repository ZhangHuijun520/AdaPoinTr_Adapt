import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__random_1_labels.npz', 'bytes': 77647, 'sha256': 'b5dfcc62b0c5921ebeca66a38fc366691b34591b6aecb8e165f579ed0ad729db'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__random_2_labels.npz', 'bytes': 76803, 'sha256': 'aed1e54bf54021b491909a31ab401c4f0b4e0e74266bb47e4f1dd08503f26f47'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__bilateral_labels.npz', 'bytes': 75694, 'sha256': '2160acd5cb9ca6139647ed86a873c55ef6e0b8a1664d34a4f41c1d023a8cc4e5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__frontoorbital_labels.npz', 'bytes': 72067, 'sha256': '33ad184d4a10fde10fb74c3d905b7c164d3cfc04dc100153403aeb4b1504173a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__parietotemporal_labels.npz', 'bytes': 74887, 'sha256': 'cea1ab887d05bbfbb79e676d1de14c8ca407aac186978059e00ae543851a2221'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
