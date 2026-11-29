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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__034__parietotemporal_8192.npz', 'bytes': 156845, 'sha256': '17832af8497736bb052a592034b9d48467423eaf9b49748cd97e0e6504ad3571'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__034__random_1_8192.npz', 'bytes': 157614, 'sha256': '730731b1f4ec86e297c6208859ba23d9434bf7dc56e74c433f507c8b5bee71f7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__034__random_2_8192.npz', 'bytes': 157251, 'sha256': '7531f00e926fbd31a74a9ccdc48738e3f17d0c1c42dcef85a82af137cb7532fe'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__035__bilateral_8192.npz', 'bytes': 156784, 'sha256': '97c09e7097da211e9d5885bbc53886afff30d6f57e7225bce928d6dabc5939c5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__035__frontoorbital_8192.npz', 'bytes': 155428, 'sha256': '8582ffa7b1aa4167a5fbdce790bce9252f959b28638e1b552b5230e5851994b9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__035__parietotemporal_8192.npz', 'bytes': 156948, 'sha256': 'b1cb11d9b7684de9398b0eef64eb71e43dda3e0cb1e8eeeaffba97a7de567460'}]
print(json.dumps([exact(r) for r in rows]))
