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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__008__random_1_8192.npz', 'bytes': 154927, 'sha256': '150838e89624ff7830805d36a9d5f2549fdb23af9f8d78d52c3dce4a810d024f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__008__random_2_8192.npz', 'bytes': 156795, 'sha256': '4f513a13121d6343b78a0acb5b3c394855e96c2144e39279dc9a44cae0dc9536'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__009__bilateral_8192.npz', 'bytes': 156488, 'sha256': 'eaddb944645d9cc95a2674824d2c790ae26eea862be95c7184d65d0464901e0b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__009__frontoorbital_8192.npz', 'bytes': 155532, 'sha256': 'cb2711ff823e7e725d18d9dd369ed08ba2a8ba3550a11ad53788617ec15a3504'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__009__random_1_8192.npz', 'bytes': 157549, 'sha256': '89acfa3b6180def04d7d43e2b97edf78eea673da8ed3e681bf40c99782177539'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__009__random_2_8192.npz', 'bytes': 157082, 'sha256': '43fd7207770dcbd2b2c315e3e5b851907eb7da58cdbeb1513be245d4557bd64c'}]
print(json.dumps([exact(r) for r in rows]))
