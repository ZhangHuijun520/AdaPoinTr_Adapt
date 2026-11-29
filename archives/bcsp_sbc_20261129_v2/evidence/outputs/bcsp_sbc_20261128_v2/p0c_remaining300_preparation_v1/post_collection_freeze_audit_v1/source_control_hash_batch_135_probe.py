import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__113__random_2_8192.npz', 'bytes': 157591, 'sha256': '404694a6614ed0f331aeecac42b71b7ecbd27f8e607238d83efd4fcbe21fb570'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/authorization_v1.json', 'bytes': 441, 'sha256': '109b91f0f0714a43b2845dbfc38d78ab5577b1c60a99a81011dc5b2fbeab3d8f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/runtime_v1.json', 'bytes': 228, 'sha256': '897fa05b68c7e0a291c5449ab8d1c2177278533769506dfc8390758f2dd2d1cb'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
