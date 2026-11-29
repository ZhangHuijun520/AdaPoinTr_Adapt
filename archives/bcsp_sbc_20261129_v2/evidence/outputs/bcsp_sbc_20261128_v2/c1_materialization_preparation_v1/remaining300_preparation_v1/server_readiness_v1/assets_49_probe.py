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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__075__frontoorbital_8192.npz', 'bytes': 155425, 'sha256': '90ee27eee115de7b5e0d15e730e12f8345a7023c1f134d2fecc419b0fcf14466'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__075__parietotemporal_8192.npz', 'bytes': 156681, 'sha256': 'df89f2584d08444791ee1aa5a45c6a7cd711a359c375fb154d18ec9f04eaaa5d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__075__random_1_8192.npz', 'bytes': 156583, 'sha256': '98b960f8912af399b2f3c9190108351b2a6386640651d5a2767af309879d48fd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__075__random_2_8192.npz', 'bytes': 156268, 'sha256': 'ebadfc24c398dba7d6a8b1ba5212b905ce3716fbb3dabb6dc8d3042042d3c5d6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__078__bilateral_8192.npz', 'bytes': 157629, 'sha256': 'c8f90e41241f67659ae28ddb54ee33c592c569c57a373a5a8922b0a03aada4a4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__078__frontoorbital_8192.npz', 'bytes': 155906, 'sha256': 'cfc45798448c9021c3e51231afd5a025d34b2cf11b70aeb5ec9489f24d2b918e'}]
print(json.dumps([exact(r) for r in rows]))
