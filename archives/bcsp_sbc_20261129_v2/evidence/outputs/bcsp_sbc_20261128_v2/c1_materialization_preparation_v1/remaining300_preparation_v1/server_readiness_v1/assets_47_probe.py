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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__071__random_2_8192.npz', 'bytes': 158053, 'sha256': 'd22a2229751a5229837360c136e0deacb4b80093d388d246835acf15a67556e3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__073__bilateral_8192.npz', 'bytes': 155859, 'sha256': '4fe4dd599127ed8217880e4f97ea8b50799af9829de39854ce46fdc91c077ec4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__073__frontoorbital_8192.npz', 'bytes': 154005, 'sha256': 'e80f9d4908757619ccc4057e622dfbaaed57c3f1b0b7498707f7f63e5b9ece43'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__073__parietotemporal_8192.npz', 'bytes': 157681, 'sha256': '205d462c5b3e411d85a3deb3eee6b7afdfda2cca9d54d3beeb611fe2c9e15f1a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__073__random_1_8192.npz', 'bytes': 158074, 'sha256': '9307988a66b211d02aabb076b2e125b91dc90e93e908011db533a4f1fc3f2d67'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__073__random_2_8192.npz', 'bytes': 157975, 'sha256': '567f11144bcd0950301bd0a9920fd0fbee11b8dc6a619bd78c7f53fdda735742'}]
print(json.dumps([exact(r) for r in rows]))
