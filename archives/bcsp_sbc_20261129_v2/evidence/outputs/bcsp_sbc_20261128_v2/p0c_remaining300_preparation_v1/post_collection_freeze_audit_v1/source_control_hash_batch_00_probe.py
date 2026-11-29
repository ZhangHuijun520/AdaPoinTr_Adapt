import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/sbc_remaining300_entry_v1.py', 'bytes': 11941, 'sha256': '99a3b041da4bb2f7151e793d149d7bb33e9a333341ac1afb83cc68f71edbb7b2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/bcsp_sbc_fc_capture_v3.py', 'bytes': 8007, 'sha256': '5afd7d5775ca66349e1756abcb17405359c6f7364a1327820c0f953a0231474b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__000__frontoorbital_labels.npz', 'bytes': 68331, 'sha256': 'a7bbe30f0deb8d4f83dafead6e0a906d5f616d1668e79e23b259600e1ddc25f6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__000__parietotemporal_labels.npz', 'bytes': 72478, 'sha256': 'd0090f93bc44e582f44021328594b8acfb55df75957c1ba083c30b82d609cb71'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__000__random_1_labels.npz', 'bytes': 74420, 'sha256': 'b84caee220991ee83f3bd17b372ba447876ad067eff1db69605a04e200a7c9a4'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
