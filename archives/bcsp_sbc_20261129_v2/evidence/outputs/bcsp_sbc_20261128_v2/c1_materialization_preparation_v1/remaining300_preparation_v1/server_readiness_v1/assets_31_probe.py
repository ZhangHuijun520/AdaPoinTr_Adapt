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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__035__random_1_8192.npz', 'bytes': 155681, 'sha256': '09ade16d4473e899e079e2e21c3a5b4e58ba85c7a217119faba5d47cd971d28e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__035__random_2_8192.npz', 'bytes': 155572, 'sha256': '3bdd20502d25e22d60a4020ee03ed6d48ed26e2f2822e59a09657990d3ae6a94'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__037__bilateral_8192.npz', 'bytes': 157649, 'sha256': '7074823f702bdbd97e83b7ee8f7be0339347f0dc5bc9a729d9bed5881391f200'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__037__frontoorbital_8192.npz', 'bytes': 156809, 'sha256': 'd27ad271e0d1da5df439687f64b244dbab82ed13dc415a4aa6173f89ace7a073'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__037__parietotemporal_8192.npz', 'bytes': 157347, 'sha256': 'bd27b8da33b856d438e5f2e097f67ee7b76df40cdb62ecd0c9ff4d401dc55f22'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__037__random_1_8192.npz', 'bytes': 157899, 'sha256': '0354a3885fe80f4cc16941ed7a7e630ff70f1ab1eea40b910e6123a1294c00d9'}]
print(json.dumps([exact(r) for r in rows]))
