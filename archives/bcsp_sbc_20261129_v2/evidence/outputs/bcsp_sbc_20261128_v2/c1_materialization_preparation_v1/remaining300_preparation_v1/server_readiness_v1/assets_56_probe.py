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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__089__random_1_8192.npz', 'bytes': 156197, 'sha256': 'fe25d172aee4b9ae1e8ef3a92bda67e7bb82aa5a60e3013b9ef8d17410a482fa'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__089__random_2_8192.npz', 'bytes': 158228, 'sha256': '819f741b3e4dd2fdbe9dae13fbac90e7f51eb4103eb516e523afc068fc6678b1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__091__bilateral_8192.npz', 'bytes': 157325, 'sha256': '42e14c1bf3f5774d317a4000a516c02c9039152362d35b7c23e0eb249c48a5b1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__091__frontoorbital_8192.npz', 'bytes': 155585, 'sha256': '8b248de278bfea636db8987a0ef17c72a39fc5d587978f91de0139e4a00d5568'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__091__parietotemporal_8192.npz', 'bytes': 156189, 'sha256': 'f2d5a99826f434f1e18aaa5df6ea200d72d4c807fd5b96591cac15a28dd998b8'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__091__random_1_8192.npz', 'bytes': 157061, 'sha256': '59238d8247baea174e71a7f05902a53e4e7ab01ab9451446cf21cc11a76d350f'}]
print(json.dumps([exact(r) for r in rows]))
