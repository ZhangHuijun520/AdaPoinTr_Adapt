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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__033__frontoorbital_8192.npz', 'bytes': 155119, 'sha256': '5d8c67624439c7e290f35b02abf8b209ceb51d1a515a23e68d3f4dacf9e0c808'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__033__parietotemporal_8192.npz', 'bytes': 156828, 'sha256': '78c3d11f6da0b13a9b6f3197568dc91de07a818247be1abb5c72b9f6ef8b59d9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__033__random_1_8192.npz', 'bytes': 156919, 'sha256': 'bdf9de52b42528267cca086d0736ae85aec8da01103e577fb296509a877240e1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__033__random_2_8192.npz', 'bytes': 157809, 'sha256': '967106f15f210d90a5b93031b2accf7b7efbef57149748daf4c3b38dee239fa7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__034__bilateral_8192.npz', 'bytes': 158061, 'sha256': '2f87f672875d3978b1bb67ea0c021f4f550d11e358f6b9ca739dd0cb12b0cb02'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__034__frontoorbital_8192.npz', 'bytes': 156615, 'sha256': 'ac2efbed96d8191cb0f19d29d7f8fe228f55d12d6e2e628b26bd37134f12f8c7'}]
print(json.dumps([exact(r) for r in rows]))
