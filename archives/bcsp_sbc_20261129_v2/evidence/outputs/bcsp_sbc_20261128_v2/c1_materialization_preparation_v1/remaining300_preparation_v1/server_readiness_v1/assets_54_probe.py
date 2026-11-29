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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__085__frontoorbital_8192.npz', 'bytes': 155177, 'sha256': '80c9a2cec4ebf41ce2bd9714fb488348880e1a2070a24f0c87b1ba4e0e94edea'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__085__parietotemporal_8192.npz', 'bytes': 155738, 'sha256': '1327d13069792073727625ba8f92371e54f342ebd9c3100adf4f0d0b6fa1a327'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__085__random_1_8192.npz', 'bytes': 157885, 'sha256': '62bd79a4871fde428152fc4e15149cae477eaa960fb6df7fbb28253a1547fba0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__085__random_2_8192.npz', 'bytes': 156905, 'sha256': 'a45d0bdc355a731f4fe360bfae8ac48bf71180a7e10fc4c41665bbc458b4fa40'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__087__bilateral_8192.npz', 'bytes': 157212, 'sha256': '76a1c609e2803845929f8b9f5616f773cd8feddcd9a731dc3cbecc63759c56f5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__087__frontoorbital_8192.npz', 'bytes': 155944, 'sha256': 'a95ae006c5a4ca838880fcadf961ec2be8e1806fa03da71a34c1bbd04a4a12c9'}]
print(json.dumps([exact(r) for r in rows]))
