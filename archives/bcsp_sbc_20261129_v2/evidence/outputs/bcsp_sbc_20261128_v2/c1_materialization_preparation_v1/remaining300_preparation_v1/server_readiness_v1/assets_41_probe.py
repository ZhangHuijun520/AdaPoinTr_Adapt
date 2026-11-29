import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
def exact(r):
 p=Path(r['path']);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 t=p.lstat();assert (s.st_ino,s.st_size,s.st_mtime_ns)==(t.st_ino,t.st_size,t.st_mtime_ns) and h.hexdigest()==r['sha256'],str(p)
 return dict(r,verified=True)
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__058__random_1_8192.npz', 'bytes': 157909, 'sha256': '1707481e9f307f436cde79846d15d87924a08f5ef885340afef7cd5b6bbe7a58'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__058__random_2_8192.npz', 'bytes': 157740, 'sha256': '492e0f24a63a142901657b4a009564b023fcee57ed320880af892b024bc599ae'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__060__bilateral_8192.npz', 'bytes': 156683, 'sha256': 'e9ea7f8afc3f4749633c4e4d416e91430379742de66dce820e6c1b6dfc890177'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__060__frontoorbital_8192.npz', 'bytes': 155336, 'sha256': '24c3d78f874ba425a169263e06bca757e9ca66e08582b7d3068a8717027ce18e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__060__parietotemporal_8192.npz', 'bytes': 155949, 'sha256': 'fffd76ea9cd1143687914e3b655c5e190cdaea76556d91efb2dcfbbb6615d5fe'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__060__random_1_8192.npz', 'bytes': 155684, 'sha256': 'b4eb51a9774b9ea0688e2d449e9cd8c7838f8b4de117e7b6dc39bc3ab2f0ebd9'}]
print(json.dumps([exact(r) for r in rows]))
