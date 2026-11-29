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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__009__parietotemporal_8192.npz', 'bytes': 157240, 'sha256': '050330c32435796276c9b54db6d35ef62569508e33576dc6e31a9dd130e2d813'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__010__parietotemporal_8192.npz', 'bytes': 157678, 'sha256': 'afc2310cdbb550266cfa529dfac5415830f18e3cef9d18dea2d0d6b8291b43c1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__017__parietotemporal_8192.npz', 'bytes': 157403, 'sha256': 'c179af90f57040bac6222703f2a0e7d82826a4ea21840526982e0a2fb8afbc38'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__018__random_1_8192.npz', 'bytes': 158045, 'sha256': '82e1271d6b85a185966b3a787efa849f7d708398c3cbad9faa8cdd1c5c453919'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__019__random_1_8192.npz', 'bytes': 155718, 'sha256': 'a597b2ad768d701b123c13b5ff2b79a28532a08b566c64843b0626d033e1ee4c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__021__random_1_8192.npz', 'bytes': 157644, 'sha256': 'f90c5b1c146e7c335a1fc84159a7df6dc479f5d43d0e6b8f24751750e2c5eb37'}]
print(json.dumps([exact(r) for r in rows]))
