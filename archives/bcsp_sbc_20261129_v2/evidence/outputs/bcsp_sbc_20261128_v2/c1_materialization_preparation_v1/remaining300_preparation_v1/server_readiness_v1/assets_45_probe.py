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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__068__parietotemporal_8192.npz', 'bytes': 156509, 'sha256': 'aa815380f006081266eb18a3d3341fd252ebc3196c98541d4eb656736b6ece3e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__068__random_1_8192.npz', 'bytes': 155775, 'sha256': '586758ede1a0d2b548c9f2f4dafb9f6edd22b58494dadd11e1d8911b813cc370'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__068__random_2_8192.npz', 'bytes': 157112, 'sha256': '9a07b50a7c23c024d522d7a61a5578e52391548cbc747b43ca23150f6f0ce960'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__069__bilateral_8192.npz', 'bytes': 157384, 'sha256': '2b4e1b114481f07e4babbbf9c7647ff421dd0dd2123523eea71b17711d8ad00b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__069__frontoorbital_8192.npz', 'bytes': 156320, 'sha256': '1da050258de3a4b7a767250985fc471a3b9364a88576fcf8ef84e5f9fb1a6b8f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__069__parietotemporal_8192.npz', 'bytes': 156853, 'sha256': '5c25d321bd5478d75a6b68fc2f7e7fa463f67291d5a4c5add3298f24f2dcbcde'}]
print(json.dumps([exact(r) for r in rows]))
