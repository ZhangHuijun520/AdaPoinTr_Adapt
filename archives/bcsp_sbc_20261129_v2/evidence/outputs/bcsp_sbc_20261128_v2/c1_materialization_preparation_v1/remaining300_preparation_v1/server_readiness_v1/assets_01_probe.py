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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__000__bilateral_8192.npz', 'bytes': 158057, 'sha256': '90f41c3044029658eccde2d7e3f3182b6aac9f2af5fa3977c7d723af95acec98'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__002__bilateral_8192.npz', 'bytes': 158217, 'sha256': 'bc620999c2f1edadf80ec03431a4dd8e85b162818d96f835f1c9544a2d16f6b0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__004__bilateral_8192.npz', 'bytes': 157128, 'sha256': '6f3cf42d880e10cd43d53a56fe409090d0104926c78948fcb7e3b0346a9c9b73'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__005__frontoorbital_8192.npz', 'bytes': 156801, 'sha256': 'd3283d3e33c28fa5a6829d4f1cf4a039617e684640920e98db4415d263cb77f7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__006__frontoorbital_8192.npz', 'bytes': 156481, 'sha256': '2ac249ac7272d564bb27f5593829b3227c811fbd775ab411486ec84a4a9716d0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__008__frontoorbital_8192.npz', 'bytes': 155928, 'sha256': '4c08634f71b9e8e2155a3d5b95241488b62a4d8df8863f475ca732d47cb48ac8'}]
print(json.dumps([exact(r) for r in rows]))
