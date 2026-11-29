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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__024__parietotemporal_8192.npz', 'bytes': 157271, 'sha256': '23628bc0b6e7b469961217273e68e0a03da8cbf054b58306d6c02eb037366286'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__024__random_1_8192.npz', 'bytes': 156540, 'sha256': '98386a3451eab8629080a3059c190e30a5df08e84841c387b35e19ed02458459'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__028__bilateral_8192.npz', 'bytes': 157737, 'sha256': 'ef5c2f70fd6b88ac976d1248559ba4a7493b83821390472c82fe6fc2cb1c4251'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__028__frontoorbital_8192.npz', 'bytes': 156585, 'sha256': '164cf5fe4000b307560307d76dae09edddd2e30fcdf98c64a59a006b5e508cb9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__028__parietotemporal_8192.npz', 'bytes': 157043, 'sha256': '7e32a3d2e4298e480969b4d41189fbd9b3a999ba07931208cc06dc910e915eb3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__028__random_1_8192.npz', 'bytes': 158297, 'sha256': 'ab0d4e9d4074fa7ec6329e35a807213f1bf05002a32031dec2f5e2465cfb7877'}]
print(json.dumps([exact(r) for r in rows]))
