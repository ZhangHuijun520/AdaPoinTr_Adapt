import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__053__random_1_8192.npz', 'bytes': 157316, 'sha256': '4d0ca178324ae4b245bb0235b8df29d8734dfb743546d6dce644ac216e4a74f0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__055__random_1_8192.npz', 'bytes': 158374, 'sha256': '8178acb0962f8c35c0064816b75c224f51566647445597b99a9f903e3aad83c0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__056__random_1_8192.npz', 'bytes': 158060, 'sha256': '42a5a76eef8ea4777741601092678fbd095aa357614f0d2da1dfd5aa12aaef14', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__057__random_2_8192.npz', 'bytes': 157857, 'sha256': '77d8bcf36b895a0a6f2f8fd72c78b579556d874ddf38282c0bbc1873cc7ecd55', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__058__random_2_8192.npz', 'bytes': 157740, 'sha256': '492e0f24a63a142901657b4a009564b023fcee57ed320880af892b024bc599ae', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__061__random_2_8192.npz', 'bytes': 156136, 'sha256': 'f2e2786c928bd6233f4a33206e3fc91091e8f82446755cfc29bfa4eb3b343449', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__063__random_2_8192.npz', 'bytes': 156980, 'sha256': '1a24901f0f9a8a8719633e8785e61d2f58978479860f84007c59232b676c95c2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__random_2_8192.npz', 'bytes': 157888, 'sha256': '10b6e4a718d0ad7b200b2aaa6eb7b710d1dbf999a5f2c17d67f2031a9c02d4e5', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
