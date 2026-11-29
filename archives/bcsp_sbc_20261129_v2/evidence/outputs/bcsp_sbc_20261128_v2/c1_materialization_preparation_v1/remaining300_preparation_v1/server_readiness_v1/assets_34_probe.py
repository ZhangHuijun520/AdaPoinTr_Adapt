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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__045__frontoorbital_8192.npz', 'bytes': 156642, 'sha256': '6dfcb395b6863ba69ffd46378b989343f5998e54a34e54c7e4da3cfba7ea6f81'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__045__parietotemporal_8192.npz', 'bytes': 156510, 'sha256': 'cfb96119e2679799eab494f98f859825a2410b98b3ea9753d3ec86a22c900d70'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__045__random_1_8192.npz', 'bytes': 158059, 'sha256': '0845a47d822487e45f143ec495af702b647d96c7332cc3bb74b869cd5b7fe037'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__045__random_2_8192.npz', 'bytes': 158462, 'sha256': '3061abe8846b2646bd0c9e4aef9465db78bf787df89fed6e15c17b491d558169'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__046__bilateral_8192.npz', 'bytes': 156808, 'sha256': '886aaeda4e9dbf60081ca5903376630106efc568f5c190ccc207b494f5b718a0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__046__frontoorbital_8192.npz', 'bytes': 156833, 'sha256': '3f3607350d34cbf11ea7d2072d04bad3015f900bc43fd1d17626da50713a205d'}]
print(json.dumps([exact(r) for r in rows]))
