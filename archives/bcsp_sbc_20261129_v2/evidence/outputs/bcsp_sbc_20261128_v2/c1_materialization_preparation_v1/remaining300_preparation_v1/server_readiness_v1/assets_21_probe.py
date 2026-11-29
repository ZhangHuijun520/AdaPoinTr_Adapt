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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__010__bilateral_8192.npz', 'bytes': 157456, 'sha256': '5569bcccbb1897f4f05b7ef89b3565ebfa207f47d2bbf7a443cae4a10cf624a3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__010__frontoorbital_8192.npz', 'bytes': 155921, 'sha256': '8d2136fd7068f58c7c1682198d02d99410436d0414f9fd1b697d2e8762e1d9bc'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__010__random_1_8192.npz', 'bytes': 158258, 'sha256': 'fac6a73047a7d70893ddb1f235254ef4c5b309b227616b3af1638173e45360ff'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__010__random_2_8192.npz', 'bytes': 157669, 'sha256': '2cdb3b93cc4030ba80c5fa7b97870bcfa4081a0d0cc036fcc3db20e89ed6fb14'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__017__bilateral_8192.npz', 'bytes': 158225, 'sha256': 'cbd80279a430ad13502c4f2d29e786de6b499b8a82a57352de41150e779ad9ce'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__017__frontoorbital_8192.npz', 'bytes': 156379, 'sha256': 'a25a69f9fbd84a5f84d1d39227a6dc09dcfcc923dd4a956d4a2ee924a3f70e36'}]
print(json.dumps([exact(r) for r in rows]))
