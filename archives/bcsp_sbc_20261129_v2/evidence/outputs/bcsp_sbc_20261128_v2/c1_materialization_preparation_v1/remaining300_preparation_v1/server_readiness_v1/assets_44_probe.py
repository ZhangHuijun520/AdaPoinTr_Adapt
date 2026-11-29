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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__067__frontoorbital_8192.npz', 'bytes': 156422, 'sha256': '559676fa9ab9a73a5aa2e97b691179a358dfb836ef0adbb17fd86e98c4c47510'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__067__parietotemporal_8192.npz', 'bytes': 157812, 'sha256': 'd5c0e3c611a81a608b464b85d7b2eabc19fd1e401849151b29c026d7c8031dc9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__067__random_1_8192.npz', 'bytes': 156376, 'sha256': '8af674dfc5bb2df66e61882c86fbb49d710720153c44dc4511e4d946bed88ea5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__067__random_2_8192.npz', 'bytes': 156132, 'sha256': '36f3a0f11d6ee300855e2fb2a8e2d40cbcae271f3738e7a2fed16c827ad9c196'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__068__bilateral_8192.npz', 'bytes': 156008, 'sha256': '28a4ade66c94e80b39e4967a63361ef06c3eb7bd16a6ac93b45defe7d97fbf24'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__068__frontoorbital_8192.npz', 'bytes': 155626, 'sha256': 'ddff4f651ef75fb9806abf7b67597bb4416cd4383a5d8fedec12696a7f0b9f0f'}]
print(json.dumps([exact(r) for r in rows]))
