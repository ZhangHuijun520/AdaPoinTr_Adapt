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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__079__random_1_8192.npz', 'bytes': 156221, 'sha256': '6f252d84798dcfb9c21d195994a33047c17e84d81a3800c66a410ff3ca75795c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__079__random_2_8192.npz', 'bytes': 158023, 'sha256': 'f758e199586c44ca0575b8878b3fbc0a4d4c6408be7b0f65e4643c25a2f9bdf0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__080__bilateral_8192.npz', 'bytes': 155478, 'sha256': 'faab08e6225cd75e514de126bb8c663fada828bb3057112b910e665131b1fe4d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__080__frontoorbital_8192.npz', 'bytes': 156083, 'sha256': 'd191ff0eae7adf75d9f1cfd48cf2489b7fd17610409e0749c908eed5793847c9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__080__parietotemporal_8192.npz', 'bytes': 157683, 'sha256': '4d77a0a781c59b40434f3c01a3a2fdfaf7b0bc616d31172e1ff5ce31189561f5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__080__random_1_8192.npz', 'bytes': 155437, 'sha256': 'df2a6ad75f9eeabd0b338e4ca86a607248018921221f3f03f00cca4e283e26b1'}]
print(json.dumps([exact(r) for r in rows]))
