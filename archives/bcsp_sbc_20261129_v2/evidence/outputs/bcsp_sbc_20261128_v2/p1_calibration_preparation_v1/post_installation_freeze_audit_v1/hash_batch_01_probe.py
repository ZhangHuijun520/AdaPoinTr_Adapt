import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__bilateral_8192.npz', 'bytes': 157079, 'sha256': 'a8afe1793a9338478662b1d9b18df2bedb337dd60c3bf133c1c4284b7a22654e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__bilateral_8192.npz', 'bytes': 158217, 'sha256': 'bc620999c2f1edadf80ec03431a4dd8e85b162818d96f835f1c9544a2d16f6b0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__bilateral_8192.npz', 'bytes': 155825, 'sha256': 'b2c025c661d3ee44d99898b8a1100749a95a5ad973a72e6850c3ad4234e0c04a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__frontoorbital_8192.npz', 'bytes': 153120, 'sha256': '898596343e103cce19b82ba01ee9779ed1f3fde7e71737abe77300c33f8def26', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__bilateral_8192.npz', 'bytes': 157387, 'sha256': '44ed13250d0c8bf23b7b46f8a6f0d3e514c597b8b9ed38daca46ecb54d630e3d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__006__frontoorbital_8192.npz', 'bytes': 156481, 'sha256': '2ac249ac7272d564bb27f5593829b3227c811fbd775ab411486ec84a4a9716d0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__009__bilateral_8192.npz', 'bytes': 156488, 'sha256': 'eaddb944645d9cc95a2674824d2c790ae26eea862be95c7184d65d0464901e0b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__009__frontoorbital_8192.npz', 'bytes': 155532, 'sha256': 'cb2711ff823e7e725d18d9dd369ed08ba2a8ba3550a11ad53788617ec15a3504', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
