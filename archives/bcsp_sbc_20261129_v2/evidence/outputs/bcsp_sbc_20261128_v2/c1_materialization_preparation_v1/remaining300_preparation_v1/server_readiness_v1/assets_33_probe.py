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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__044__bilateral_8192.npz', 'bytes': 157179, 'sha256': '23407276771eb5cc6a259731c4470979e04216241ebbf80fd0f5ec7e4b10556f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__044__frontoorbital_8192.npz', 'bytes': 155951, 'sha256': '91dbe3abae37649e457e71cfb572b3be494a3b0a27415fad7880ebc69c937312'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__044__parietotemporal_8192.npz', 'bytes': 157439, 'sha256': '8b37e826755d066d337e3cac7e087c1103698fb75978d0e5c37dabb126911d34'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__044__random_1_8192.npz', 'bytes': 158129, 'sha256': '4946c29cad3113f7cf6e56b022af4358a221db0b7b0c8af610120c673d91e9c9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__044__random_2_8192.npz', 'bytes': 157134, 'sha256': '07257e851f6240b4c2e20310b19d3c41b0ab5db65364c34a9dd285eb258f781a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__045__bilateral_8192.npz', 'bytes': 158864, 'sha256': 'ca051101ffdf5224163095bf03e8539a6d90a550a8565f5281cf118fba84f78b'}]
print(json.dumps([exact(r) for r in rows]))
