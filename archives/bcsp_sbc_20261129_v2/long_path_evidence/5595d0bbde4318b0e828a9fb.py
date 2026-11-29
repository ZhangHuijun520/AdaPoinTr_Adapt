import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/authorization_v2.json', 'bytes': 399, 'sha256': 'd8f04b926f4b67b739827ed45e69c8886f726f3bf7be3dedbda90cddff354d50'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/runtime_v2.json', 'bytes': 228, 'sha256': '96b0965bf1f9f0e029bdf2b9ec7c03e242ab36a6a2bb918661bd1ee23b75c7b6'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
