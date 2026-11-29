import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_cuda_20261113_v1/bcsp_scq_factory_v1.py', 'bytes': 14176, 'sha256': 'fe5f7229aa40ba2b7e599c2bea32982f6bb33cf5f1db115b222a581c1d4af1c5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_cuda_20261122_v1/bcsp_scq_prime_entry_v1.py', 'bytes': 4570, 'sha256': '7489645de3adaaf3c6a7e03f9eb79177e0b22810358975ae5d9230f0f2afdefd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_cuda_20261122_v1/bcsp_scq_prime_seeded_parent_v1.py', 'bytes': 4461, 'sha256': '69bfbf311e6b22e5e09ce45927ac784abfb184a0fd4e6054dff3820a69fa5250'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/bcsp_artificial_gpu_preflight_v3.py', 'bytes': 32728, 'sha256': '7e645e4638624bb172567e39291da81edb6b762f0d5628844998d52e5f643291'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/bcsp_oasg_head_v1.py', 'bytes': 2508, 'sha256': 'ee92fbca3ee04bfde3c2921526bef640ca6151354acfa64029beb84b6c7b5d93'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
