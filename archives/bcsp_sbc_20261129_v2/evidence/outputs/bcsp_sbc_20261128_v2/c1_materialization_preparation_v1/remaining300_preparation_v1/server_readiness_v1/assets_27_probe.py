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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__028__random_2_8192.npz', 'bytes': 157454, 'sha256': 'dbce9443e78471280c7357d1359b4d38f9c4f0415723fdb78b5ecd374250c874'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__029__bilateral_8192.npz', 'bytes': 157714, 'sha256': '0305443709d6f49b9348cdd91bb52026c8f90d18ec150e5487571e24cf6438b9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__029__frontoorbital_8192.npz', 'bytes': 156126, 'sha256': '6c94b37882ba71a3d1689d5090792d9972e1e4a1e321d4e0b3a57ed68e6468cd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__029__parietotemporal_8192.npz', 'bytes': 157523, 'sha256': 'cfb275a5c7cae08625d3a6f618c8c67656a0b4b76bf1f408edf2fe612a615287'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__029__random_1_8192.npz', 'bytes': 156999, 'sha256': '4bfcb8e102b85e9501cbaaf47bb812321fb4fb4a667907f77aa92d8551b75489'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__029__random_2_8192.npz', 'bytes': 157362, 'sha256': '04b23d820bce833751bf921a7414d8c3ecd1ca613c04bfe70fea860d5bb939ae'}]
print(json.dumps([exact(r) for r in rows]))
