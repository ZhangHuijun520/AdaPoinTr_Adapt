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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__084__bilateral_8192.npz', 'bytes': 157025, 'sha256': '89a5e2b6dff7bb42ffeb20cc51523d25edbd79954ee4c9679ef0e5c21bd7c47c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__084__frontoorbital_8192.npz', 'bytes': 155305, 'sha256': '5435942536b760e5c2dad90822922ec71aa2e230a951064463c403f080e2a31b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__084__parietotemporal_8192.npz', 'bytes': 157413, 'sha256': '324b53b392bed0a1eb987a3968b257efd1aa8a517be20289b852cb31de6c3559'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__084__random_1_8192.npz', 'bytes': 157922, 'sha256': '8441267a0ca6a5582750eecf056f4a4a07fb47846fdeedb3ddfb4a2a91059e17'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__084__random_2_8192.npz', 'bytes': 158224, 'sha256': '3f6fbd4310958f6cc077b457edc3ea3b3f6a2bf71c6d6e7b37cfd96638d16ed6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__085__bilateral_8192.npz', 'bytes': 157002, 'sha256': '15bb93a754a066d68be67ac31c9394e2a4122b464090eb77f81967212a4e63e1'}]
print(json.dumps([exact(r) for r in rows]))
