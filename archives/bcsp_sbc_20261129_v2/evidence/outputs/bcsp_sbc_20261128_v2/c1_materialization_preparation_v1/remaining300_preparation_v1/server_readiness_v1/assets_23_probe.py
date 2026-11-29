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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__019__bilateral_8192.npz', 'bytes': 157900, 'sha256': '9ed719005c6757cdfdd95f95ad6a665055107852083f7f682d6e5acf1e94616e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__019__frontoorbital_8192.npz', 'bytes': 154995, 'sha256': '10b926df86fba34a1639cc531970fe6c50dc0e6c6e550c32e8e13bb40ca42650'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__019__parietotemporal_8192.npz', 'bytes': 157845, 'sha256': 'ca07ba54f8ea338d11abf864baeaa04955a0d4c5da4420a35a47eaf5db0973a5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__019__random_2_8192.npz', 'bytes': 158007, 'sha256': '8f7850b79b56a5ecbbe16f5497c7bb819f4f68c3d1a1d076fdb1de5fac328165'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__021__bilateral_8192.npz', 'bytes': 157896, 'sha256': 'ce6966cdd6e18f2fdf46e76acabba4ef3f5a51a3ca5e8da546d9ef075a6ac629'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__021__frontoorbital_8192.npz', 'bytes': 156821, 'sha256': 'c33703a60b5a46d1c089504c0ccf6202dbb34dc2785b12162a49ef6083e434cf'}]
print(json.dumps([exact(r) for r in rows]))
