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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__063__bilateral_8192.npz', 'bytes': 157288, 'sha256': 'b960a634e3239ba081f7dd732b3dcd6d55d8d9be1952c195e65e4da367f0eb89'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__063__frontoorbital_8192.npz', 'bytes': 156355, 'sha256': 'fa3322cd6002d6bd2b4fbae6c2151883cffec39111334daa6b111db683b5472e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__063__parietotemporal_8192.npz', 'bytes': 156892, 'sha256': 'b9affdf1289a7e81a216f13ddcc0fe077ed198e2df87aeb47507d5e160bc3c54'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__063__random_1_8192.npz', 'bytes': 156202, 'sha256': '53c850b1b3531b0e04ff6a9b5eb53932e832cee49b6b4a5068431e7464afb9ac'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__063__random_2_8192.npz', 'bytes': 156980, 'sha256': '1a24901f0f9a8a8719633e8785e61d2f58978479860f84007c59232b676c95c2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__067__bilateral_8192.npz', 'bytes': 157634, 'sha256': '0a436425cd70861969d8ca42361d06fc184411a9b90ef540ea1f41a25cdf68af'}]
print(json.dumps([exact(r) for r in rows]))
