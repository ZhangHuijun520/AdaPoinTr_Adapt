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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__017__random_1_8192.npz', 'bytes': 156429, 'sha256': 'a086c389a7207e17061012fb514c2b5f8cb0eea290ff35d17bb0832ca7926cfe'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__017__random_2_8192.npz', 'bytes': 157491, 'sha256': 'b101d061f8048e73b838524440452c5e65b9aacaf3449832c1057e9de3f79bbf'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__018__bilateral_8192.npz', 'bytes': 157308, 'sha256': '6de2a8526145c1f5ea96eb61385fcdced6cfbfa10ac04761e5af2b69addd187e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__018__frontoorbital_8192.npz', 'bytes': 155718, 'sha256': '62e992fe877125a3fb1c240a2a4f055e49221c48bd27152a54454e150787dac6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__018__parietotemporal_8192.npz', 'bytes': 156989, 'sha256': '1ce65750e86f9590972ba061d510034f8d56ece0c1a51110b98d7faf9ef9b09c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__018__random_2_8192.npz', 'bytes': 156737, 'sha256': '06631ae03228d44f39e25014821cae32c5f162c751b842c1a8d7b6ffb2b6ff15'}]
print(json.dumps([exact(r) for r in rows]))
