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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__093__bilateral_8192.npz', 'bytes': 156151, 'sha256': '120c62715ad47272eb640292154183a934462b43c220da9638aeb0a4249dbc3e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__093__frontoorbital_8192.npz', 'bytes': 155648, 'sha256': 'abaa2b25a2827eec2c2824381d28f96788ebe5a6926701c5c9a38a608d9141a6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__093__parietotemporal_8192.npz', 'bytes': 156710, 'sha256': 'c6bfc94204f7e9a3eb2b4db026234f75201779cfe33e391ab30f18319fb98023'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__093__random_1_8192.npz', 'bytes': 157304, 'sha256': '7665b2d11c3e7701dec2d4c697bd4675fc399980b9e350dd609c64dd50202439'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__093__random_2_8192.npz', 'bytes': 157688, 'sha256': '16b73f57716ed96ae65eff4993293b8ec87e230443d9f5cdff27dbcd1b48bdce'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__095__bilateral_8192.npz', 'bytes': 157690, 'sha256': 'ff818f376c1561862bf6cd47c99554e5942288a84c06aabd61d8312002003d7f'}]
print(json.dumps([exact(r) for r in rows]))
