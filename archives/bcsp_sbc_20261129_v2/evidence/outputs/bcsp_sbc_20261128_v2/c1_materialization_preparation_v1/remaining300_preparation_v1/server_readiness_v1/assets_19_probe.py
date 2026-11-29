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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__006__bilateral_8192.npz', 'bytes': 157387, 'sha256': '44ed13250d0c8bf23b7b46f8a6f0d3e514c597b8b9ed38daca46ecb54d630e3d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__006__parietotemporal_8192.npz', 'bytes': 157337, 'sha256': 'c519ff2bcfab6a8d0b2fcffe6b3a2a388295848633aeaac2bad832f09c865761'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__006__random_1_8192.npz', 'bytes': 157770, 'sha256': 'cfef8e6e3e093599e62fcfd2ea328db67414836918c579cbcbe4c25e0a9c6bbe'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__006__random_2_8192.npz', 'bytes': 158654, 'sha256': 'fae5894fd1e2c5d1ebdf8ee7fdbf88b7c26d7e2a87ee3816286f54d8ceaa811e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__008__bilateral_8192.npz', 'bytes': 156720, 'sha256': 'e62b9dd5f53f7c422c5b6a09b3af0d8b12911b2b478476e3e095aa3e05e12258'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__008__parietotemporal_8192.npz', 'bytes': 156376, 'sha256': 'cb8bd0536beb9985004d2a61241230c1faa7246038de9e6a87973185f51c371c'}]
print(json.dumps([exact(r) for r in rows]))
