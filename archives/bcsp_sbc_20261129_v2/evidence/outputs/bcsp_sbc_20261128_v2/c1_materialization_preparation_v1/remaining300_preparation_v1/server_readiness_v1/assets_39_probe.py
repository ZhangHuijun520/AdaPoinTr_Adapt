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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__056__frontoorbital_8192.npz', 'bytes': 155967, 'sha256': '9e9545bf55b0aca67d2d940135f48933817b485547ac860b1caf5b345380594e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__056__parietotemporal_8192.npz', 'bytes': 156489, 'sha256': 'c16c40d59adb3dbb2ccd1d51b118e992154c929e0449cb7621820ab19266747e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__056__random_1_8192.npz', 'bytes': 158060, 'sha256': '42a5a76eef8ea4777741601092678fbd095aa357614f0d2da1dfd5aa12aaef14'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__056__random_2_8192.npz', 'bytes': 157647, 'sha256': 'fc6182a792dc030b084327e70a261ee23cd3400178fb500038a088d61e3f55df'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__057__bilateral_8192.npz', 'bytes': 157726, 'sha256': '984f9c82d70c00846b066695135e2042eea822b217f8cc595fb46c1099091588'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__057__frontoorbital_8192.npz', 'bytes': 156472, 'sha256': '6b0f19f3274a65c09fb1e721110660df77aa08834391ce4d129748f22c8c6e11'}]
print(json.dumps([exact(r) for r in rows]))
