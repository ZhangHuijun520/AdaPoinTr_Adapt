import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__105__random_1_labels.npz', 'bytes': 76915, 'sha256': '753dfa6e15367280411bd8dbc5a7dff9df643f962ce59bba38db37aee768f32a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__105__random_2_labels.npz', 'bytes': 78726, 'sha256': 'b8e83ad66b56adeee5101cc69230025e65e97a33ea5ef3a2f26cf3bc5a59870a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__107__bilateral_labels.npz', 'bytes': 78238, 'sha256': '18b6a1a432453999f4809cbdaa9ff77c53c075e72cd457662b0615671bf48cbd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__107__frontoorbital_labels.npz', 'bytes': 72857, 'sha256': 'f35e32a81da7b5cbe996509122e78cda13c6204668bfb177513c907e6177e940'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__107__parietotemporal_labels.npz', 'bytes': 75312, 'sha256': '7bef370fa26de5cb1d6887091be9f06b926c5d6eff410a6176179bd06bb8e0a2'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
