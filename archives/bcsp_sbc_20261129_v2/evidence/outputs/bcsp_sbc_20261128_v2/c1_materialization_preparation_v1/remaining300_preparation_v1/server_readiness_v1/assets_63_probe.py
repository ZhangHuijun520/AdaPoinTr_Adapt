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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__110__bilateral_8192.npz', 'bytes': 157960, 'sha256': '94a55a3cf3b22f4f36a4dc80c308eba4a1350ebe27b0796d4e6c66a9c7305166'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__110__frontoorbital_8192.npz', 'bytes': 156730, 'sha256': 'ed3e3a733cb20fde5718dbaf2a3011ea7bcaf55d3975f8ffe350221ba716c4dd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__110__parietotemporal_8192.npz', 'bytes': 157614, 'sha256': '4d9f3c6a958c7feed32735dc4f4b072f0ad03fbf984d05e1cb916bd49d4aa151'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__110__random_1_8192.npz', 'bytes': 155758, 'sha256': '237007a4f30d33971b197533d3210f6d080af707ef39c921e06a4b0fe045828b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__110__random_2_8192.npz', 'bytes': 158146, 'sha256': '216dbe6f7b936d8104498d2747879426a46103496ad2f3fca9084541512a38df'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__111__bilateral_8192.npz', 'bytes': 155935, 'sha256': 'e5eddd4c33bbf51ec3f4c395a344be9e842d22b533a6066d66f6d6e35f74dcd9'}]
print(json.dumps([exact(r) for r in rows]))
