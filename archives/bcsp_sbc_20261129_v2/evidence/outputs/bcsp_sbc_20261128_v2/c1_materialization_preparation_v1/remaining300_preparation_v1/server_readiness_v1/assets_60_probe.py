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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__099__parietotemporal_8192.npz', 'bytes': 155403, 'sha256': 'e45f316a8e2cb6a3bf97aa62ee79b8261c4d030fe42525a74508ad244d38d334'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__099__random_1_8192.npz', 'bytes': 155902, 'sha256': 'd0b7036b769d89668586c6b50f876953e71a153316b80d4e8ccbbd251cce3c93'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__099__random_2_8192.npz', 'bytes': 153229, 'sha256': 'cc09a78493ad5cefb6087423d2ae7577f365d4e6d85ab1cf59566be9b0ef6bad'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__101__bilateral_8192.npz', 'bytes': 156894, 'sha256': '2178dae2888a3d7ce05e6b5d50e169f5093fd57f2443e29943ff84a2d2008081'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__101__frontoorbital_8192.npz', 'bytes': 155545, 'sha256': '47529f9f7f1b047d5dbb6ea9780fca4e77525f16c408249585f4bf0237700bfb'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__101__parietotemporal_8192.npz', 'bytes': 156821, 'sha256': '84abea4264ce12b6842821bf84692517a3d250761aa6ad5615c0892e7f5153bf'}]
print(json.dumps([exact(r) for r in rows]))
