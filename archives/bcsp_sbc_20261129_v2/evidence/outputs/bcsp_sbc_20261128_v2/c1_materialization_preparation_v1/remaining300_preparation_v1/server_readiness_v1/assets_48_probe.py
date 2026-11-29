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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__074__bilateral_8192.npz', 'bytes': 156880, 'sha256': '11a2e4db1917af3ca8c64000041f4e17e69b6848bafe44072e16282d520e3427'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__074__frontoorbital_8192.npz', 'bytes': 153299, 'sha256': '8b536003d53632acae09a5b27ea86d4ea1b8d97dd820f708d7bde87e2d4ff727'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__074__parietotemporal_8192.npz', 'bytes': 156163, 'sha256': '2439b14214ca7bde11e9cefcf0e410b3891f1f438592b392c36f2af6f0f6a521'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__074__random_1_8192.npz', 'bytes': 156321, 'sha256': 'ca4901ba60c3c136a3b97e799a0c8b9dc3761601654ec4f610755a56c8da3fb7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__074__random_2_8192.npz', 'bytes': 156721, 'sha256': '38d158514025445c9f45409a2bf20f1d97be70dcc6ce7194ec0e148ee25d03e7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__075__bilateral_8192.npz', 'bytes': 156668, 'sha256': '5fbb9d2d1db43a51d6eb95975bd36171a99be8574a7dd0682484627e4fd8d480'}]
print(json.dumps([exact(r) for r in rows]))
