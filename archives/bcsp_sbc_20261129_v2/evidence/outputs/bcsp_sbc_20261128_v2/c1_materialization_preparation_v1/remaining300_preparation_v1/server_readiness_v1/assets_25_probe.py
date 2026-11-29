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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__023__bilateral_8192.npz', 'bytes': 158379, 'sha256': '9ff79fdc1b33537229f46a70426e37f21a92f3875b64cd58fead4fc6c82713a5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__023__frontoorbital_8192.npz', 'bytes': 156008, 'sha256': '7ef15137cc576d4e220752f6d2f4abcac68153d029b75a80c9a06338af7c4e9a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__023__parietotemporal_8192.npz', 'bytes': 156391, 'sha256': '8ab138fe4114a0458d0be3ba0fb0cd9d51dea18b82b66b0ec27b5df8195abb0f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__023__random_1_8192.npz', 'bytes': 155738, 'sha256': '8f9c64e2d89d2e4c41befca0e12e43765b4473ae0705a69869acba0544de90da'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__024__bilateral_8192.npz', 'bytes': 154936, 'sha256': 'a933cad373aed244b0b203e99c096b927f8eb26edb70b222e5e7c18e810969dd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__024__frontoorbital_8192.npz', 'bytes': 155168, 'sha256': '5af52485a13335f94e01ccdc4f8484e9c4445574800eb54fb51fff15bbac6f9e'}]
print(json.dumps([exact(r) for r in rows]))
