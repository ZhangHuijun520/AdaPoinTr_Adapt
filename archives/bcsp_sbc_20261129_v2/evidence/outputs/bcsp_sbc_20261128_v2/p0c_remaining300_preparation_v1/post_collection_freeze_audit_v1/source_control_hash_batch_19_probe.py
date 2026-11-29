import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__random_1_labels.npz', 'bytes': 77277, 'sha256': '91948bef69c73a29a103002c12b5c61a45f2203b513d46708b3c7adead03bc49'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__random_2_labels.npz', 'bytes': 77338, 'sha256': '6227ad0ce77229a532281e5e417d4a01710add538185e4963f4f2ef4a79c1633'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__bilateral_labels.npz', 'bytes': 73339, 'sha256': 'e3051decfd1a6bb3f1daa675cc133e05c6d9aa28ef56d9bd8b79d00018f92e1f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__frontoorbital_labels.npz', 'bytes': 72649, 'sha256': '6d6498a620955a6a23df5b7cba3069e9e26466829607731e4320774a64cb267f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__parietotemporal_labels.npz', 'bytes': 75786, 'sha256': 'ff6f6c0689d44b91210455760cdc6aa87eaa309fe62ee02c500cd5ef26077abf'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
