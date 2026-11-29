import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_cuda_20261122_v1/bcsp_scq_prime_seeded_parent_v1.py', 'bytes': 4461, 'sha256': '69bfbf311e6b22e5e09ce45927ac784abfb184a0fd4e6054dff3820a69fa5250', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/bcsp_artificial_gpu_preflight_v3.py', 'bytes': 32728, 'sha256': '7e645e4638624bb172567e39291da81edb6b762f0d5628844998d52e5f643291', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/bcsp_oasg_head_v1.py', 'bytes': 2508, 'sha256': 'ee92fbca3ee04bfde3c2921526bef640ca6151354acfa64029beb84b6c7b5d93', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_seed2_b_d_20261124_v1/bcsp_oasg_entry_seed2_v1.py', 'bytes': 9891, 'sha256': 'ef64b942396ab7ba52b3cd7aa4ab41e2b0f77dceda3a6832cd086b4312f3c15f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_foldC_training_20261113_v1/bcsp_training_contract_01dt08_v3.py', 'bytes': 16531, 'sha256': '08a9af361ef0279cfccf27f9d094020501bfcc9859692ca64322d8dd4c7fd499', 'kind': 'reused'}];out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
