import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__111__random_1_labels.npz', 'bytes': 75920, 'sha256': 'd4dbd877161205c727d31dc120f93f3649d55ec352221b04286dddd0f259bd42'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__111__random_2_labels.npz', 'bytes': 77074, 'sha256': 'f744f727d6a884dd4d0451e562807439501f86def60e78e7cab24823a466cbee'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__bilateral_labels.npz', 'bytes': 78929, 'sha256': 'f80feb5dbafab9eb3b8705433f0d3f31edf3543ed68c5bf52da4f66e74034687'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__frontoorbital_labels.npz', 'bytes': 73242, 'sha256': 'a7dfbac1b4556070aa295bceec49b95a2b6a5a8e1d29d3b0f78ee211e0584f53'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__parietotemporal_labels.npz', 'bytes': 77506, 'sha256': '622a059cb4ea7b1c76b23748c6fb40b26e1f6fa3c74cd68bc30ff4de5b02f61c'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
