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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__111__frontoorbital_8192.npz', 'bytes': 155454, 'sha256': 'fb28b5f6a7b030ca6478abf209fd0700867c6b120203f23625c2cbe0ef02c475'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__111__parietotemporal_8192.npz', 'bytes': 156560, 'sha256': 'b54975bb4ac345613697eba5bed985966432286b02a34765fdb26193b9afa28d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__111__random_1_8192.npz', 'bytes': 157043, 'sha256': 'b65a8e9470edb02408bc02644af95824dfb20b661439b96042c252d33107b7a0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__111__random_2_8192.npz', 'bytes': 156562, 'sha256': '0eadaa934069af3a0998bf1f93b436b63e2d427d2dc8b7c7ff22e69e14d6c4fa'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__112__bilateral_8192.npz', 'bytes': 158852, 'sha256': 'b2463eb877d374416825af6f2d2e4492701aa9bd48a388a7ec7ca84be8b46a84'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__112__frontoorbital_8192.npz', 'bytes': 157046, 'sha256': 'a61babe83e40c7456f53bc3a77b87f6b4e356144dfa2787b31a8344cd9563b70'}]
print(json.dumps([exact(r) for r in rows]))
