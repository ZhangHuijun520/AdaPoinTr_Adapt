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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__021__parietotemporal_8192.npz', 'bytes': 156859, 'sha256': '094eebc0263a4d118ee5c1180f0ec823ea66d97b6e9e7064f1e718c3ad8fb388'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__021__random_2_8192.npz', 'bytes': 158191, 'sha256': '96cbab5e9501b61cf67acbfe2e7989673fa4a696769e602aea57a36fbf4ed62a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__022__bilateral_8192.npz', 'bytes': 158055, 'sha256': '6dad72661cf839eef4372efe4fd12c8a0b57d08d94de0dcdc99de651fefae686'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__022__frontoorbital_8192.npz', 'bytes': 156632, 'sha256': '519fbfba7fce80400c7587a91dd78b212aac591d8f0d3a8c4d3333b30c5044ca'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__022__parietotemporal_8192.npz', 'bytes': 157729, 'sha256': 'fc8fd033be8a7e481a77ff325999514db7f5b530a3c4e2b3631b57a0f988404b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__022__random_1_8192.npz', 'bytes': 157697, 'sha256': '3170e432434691abf1fafe3c9744e34a06cb5464bc0485d1b8675058e7a49f05'}]
print(json.dumps([exact(r) for r in rows]))
