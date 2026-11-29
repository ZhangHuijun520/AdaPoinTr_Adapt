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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__010__parietotemporal_labels.npz', 'bytes': 75149, 'sha256': '0afa0b4efe07ede333a6555a7e3597a17b9714cac9b19c5d201a033ff3637f1e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__017__parietotemporal_labels.npz', 'bytes': 76562, 'sha256': '63c155d1e82e6a45f2deed242dfb7875565a25ef0607b9d7f2e26f2680c0a263'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__018__random_1_labels.npz', 'bytes': 77079, 'sha256': '345519d8ee924ce191cd007ac9feff1fb247fb8ac481b356abf1e8a0150a64c9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__019__random_1_labels.npz', 'bytes': 76817, 'sha256': '3100c01228df113ae7f2152e38615f9b88c0bf6e9130250e74ce5079217245a7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__021__random_1_labels.npz', 'bytes': 77146, 'sha256': '34350cc4760786effea485d4cc6908bcd096fffd85bc718ddde53fac30ca5991'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__022__random_2_labels.npz', 'bytes': 75820, 'sha256': '164b6127b9e5d3b8b17a8ff6212f2b227054ddb655e214aa9a7eef71ae49eb4e'}]
print(json.dumps([exact(r) for r in rows]))
