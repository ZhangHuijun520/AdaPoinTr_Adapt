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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__049__random_1_8192.npz', 'bytes': 158740, 'sha256': '69754715149dd880d8d81fa4d60a71f69d84624499628f8731ec4f59966efb43'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__049__random_2_8192.npz', 'bytes': 157664, 'sha256': '504d8ab1ec63084cc79d05f6cc3254ff94d4f8ff4d3236ec4e43ea3cef85576c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__052__bilateral_8192.npz', 'bytes': 155367, 'sha256': '896d5680c90ba92b83ff9a17be2423ce94a9d6446f547682b05bf26f0b2756c9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__052__frontoorbital_8192.npz', 'bytes': 155196, 'sha256': 'b42ccfaf6b89cb67afd0c90b74055a41faebc555c6029986a79d4be4a00d1968'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__052__parietotemporal_8192.npz', 'bytes': 157375, 'sha256': '03b262e10b1c600a7bfde3ca740713ecdebc370f8f3d8d5972a293fce17f18f9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__052__random_1_8192.npz', 'bytes': 157130, 'sha256': '5f4ead14bf9db5b88200838857dba813727c4e94f94718dedeab32b6b895f426'}]
print(json.dumps([exact(r) for r in rows]))
