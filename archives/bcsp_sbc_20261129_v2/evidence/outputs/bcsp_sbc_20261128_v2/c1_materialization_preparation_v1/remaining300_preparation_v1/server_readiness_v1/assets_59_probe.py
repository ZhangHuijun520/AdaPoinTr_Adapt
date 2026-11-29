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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__095__frontoorbital_8192.npz', 'bytes': 155631, 'sha256': '81be13e2ba65e575d7532108ee8b4cf1a14c24a9851107c4aae3c971a9f0e214'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__095__parietotemporal_8192.npz', 'bytes': 157349, 'sha256': 'acbb16d433ea9b3a565f94687322d82c5bf4304f580eb43d0177690993dc510f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__095__random_1_8192.npz', 'bytes': 155859, 'sha256': '403fe3f61d3595385ec39fb07ff164a4fa75cb81a88938b9b32be1f75112f6e7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__095__random_2_8192.npz', 'bytes': 156918, 'sha256': '5306c43de38c4e28e592e7ad74a500fe3fa1b6f177441df9488f9e359d7d54a4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__099__bilateral_8192.npz', 'bytes': 156479, 'sha256': '552fd535355690b90003590e0d72e2edd07184dff50d62373eb76111c6284761'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__099__frontoorbital_8192.npz', 'bytes': 155339, 'sha256': '5a3f7bf51e70a61738cc1f846a9c40548dbb85da76196f6c66ad55cfdac91e5c'}]
print(json.dumps([exact(r) for r in rows]))
