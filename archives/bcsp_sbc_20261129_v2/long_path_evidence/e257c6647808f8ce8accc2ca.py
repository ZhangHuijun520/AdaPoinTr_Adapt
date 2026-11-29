import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_D_seed2026112102_a7jkrj_v1/ckpt-last.pth', 'bytes': 478859115, 'sha256': '90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__bilateral_8192.npz', 'bytes': 158057, 'sha256': '90f41c3044029658eccde2d7e3f3182b6aac9f2af5fa3977c7d723af95acec98', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__bilateral_8192.npz', 'bytes': 157079, 'sha256': 'a8afe1793a9338478662b1d9b18df2bedb337dd60c3bf133c1c4284b7a22654e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__bilateral_8192.npz', 'bytes': 158217, 'sha256': 'bc620999c2f1edadf80ec03431a4dd8e85b162818d96f835f1c9544a2d16f6b0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__003__frontoorbital_8192.npz', 'bytes': 153120, 'sha256': '898596343e103cce19b82ba01ee9779ed1f3fde7e71737abe77300c33f8def26', 'kind': 'reused'}];out=[]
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
