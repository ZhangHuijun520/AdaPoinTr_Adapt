import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__random_2_8192.npz', 'bytes': 157888, 'sha256': '10b6e4a718d0ad7b200b2aaa6eb7b710d1dbf999a5f2c17d67f2031a9c02d4e5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__bilateral_8192.npz', 'bytes': 157634, 'sha256': '0a436425cd70861969d8ca42361d06fc184411a9b90ef540ea1f41a25cdf68af'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__frontoorbital_8192.npz', 'bytes': 156422, 'sha256': '559676fa9ab9a73a5aa2e97b691179a358dfb836ef0adbb17fd86e98c4c47510'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__parietotemporal_8192.npz', 'bytes': 157812, 'sha256': 'd5c0e3c611a81a608b464b85d7b2eabc19fd1e401849151b29c026d7c8031dc9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__random_1_8192.npz', 'bytes': 156376, 'sha256': '8af674dfc5bb2df66e61882c86fbb49d710720153c44dc4511e4d946bed88ea5'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
