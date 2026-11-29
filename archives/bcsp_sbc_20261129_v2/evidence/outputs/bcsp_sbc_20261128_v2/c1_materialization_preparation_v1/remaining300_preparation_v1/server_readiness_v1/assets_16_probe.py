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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__023__random_2_labels.npz', 'bytes': 78381, 'sha256': '782549f03e98e41547324e6583220dd13f2d3b8dcb0b61f1be9e8c72596e2932'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__024__random_2_labels.npz', 'bytes': 75765, 'sha256': 'e693cbce9ad15e9e271b46dbeb2fdc19b11186be55fe52070ba0a1c3e752b03d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__000__frontoorbital_8192.npz', 'bytes': 155072, 'sha256': '0517c5184cde2340010773569657ea1c9756591915b688a876078f652a4e596c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__000__parietotemporal_8192.npz', 'bytes': 156250, 'sha256': 'af84304a41c25f2f9e0a1f46b0295425172c9a0575cf9b5234197d1d831b6672'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__000__random_1_8192.npz', 'bytes': 156824, 'sha256': '8c3f6013c3d9f9fc38b134d82919c1e278353c544786ab8c28e26d11ef15b735'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__000__random_2_8192.npz', 'bytes': 157840, 'sha256': '92d07651e22cd19c481f29723e1c3b50d369b0262dcfbdba4d931e450775ad53'}]
print(json.dumps([exact(r) for r in rows]))
