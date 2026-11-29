import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__bilateral_labels.npz', 'bytes': 78454, 'sha256': '58657df83cacec64ae9df5a65617a3b3ec1840d2608a026f09e9d2ce0c0a4d2e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__frontoorbital_labels.npz', 'bytes': 72431, 'sha256': 'ec2feb37bd6e99808fe7dc11f875a8e780a368721b6f36af6e27ee17c9674765'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__parietotemporal_labels.npz', 'bytes': 74295, 'sha256': '92fdbc3ca4a9de3996066b5a1bd840784acaa3a22f6085154a69fdcb713907d6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__random_1_labels.npz', 'bytes': 76992, 'sha256': '941cfdb7d2070675c37a8dd26ab3240ae809262e67775d5b747f892d2835072b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__024__bilateral_labels.npz', 'bytes': 73231, 'sha256': 'e2e357872f7d3424585608954890699e01d965095f751b49c261bd6adb9df65a'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
