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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__057__parietotemporal_8192.npz', 'bytes': 157082, 'sha256': '430824df8d00255b5f9f9fd108711630a7fbb2fa28c7f61cd49ed507c3642e63'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__057__random_1_8192.npz', 'bytes': 158128, 'sha256': 'e17c11ef90977a299e67c6066cef82f3fce56758c4c02aa40279dda0f3462c85'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__057__random_2_8192.npz', 'bytes': 157857, 'sha256': '77d8bcf36b895a0a6f2f8fd72c78b579556d874ddf38282c0bbc1873cc7ecd55'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__058__bilateral_8192.npz', 'bytes': 157625, 'sha256': 'c2537671a30afac0ec973db6ad7231e16d17724693dbdb5da5c9a3e514bd22f1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__058__frontoorbital_8192.npz', 'bytes': 157350, 'sha256': '0e1dbd5c8cd4a16f072a1bfb171128fb1640847cd6de85178c408e83ccceca1f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__058__parietotemporal_8192.npz', 'bytes': 157711, 'sha256': '425677084064fa7b357abe7022f285c4851f5c5f4bfcd26d260dc2df7cb769a3'}]
print(json.dumps([exact(r) for r in rows]))
