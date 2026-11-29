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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__002__bilateral_labels.npz', 'bytes': 78781, 'sha256': 'f14dfb97f180f8aca53d88b7682ceb3432a5498096d7491aaf7f2202f4cfbc5f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__004__bilateral_labels.npz', 'bytes': 75695, 'sha256': '92850f6080fbba0b932a41c5e7b6a4e2c93ae19dd1aa524d8181c1d0c82cffd3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__005__frontoorbital_labels.npz', 'bytes': 72431, 'sha256': '3b5c530eb94cbd581a760cb2c11dbc4fa35f013e61bfabf9de2323e06db88944'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__006__frontoorbital_labels.npz', 'bytes': 70100, 'sha256': '476780f860acdc0f7146c68c1b5a940c417772ad342b13aaa57e8c7f31933f70'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__008__frontoorbital_labels.npz', 'bytes': 71288, 'sha256': 'a8f0a2afea4d759829a9ec6b8765f042186e045a9bc8c0a2bbaf8156d73587d7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__009__parietotemporal_labels.npz', 'bytes': 78096, 'sha256': 'd22a09a0e9c2860c579009216faa2d905cf029e84e81bb3fbda4973cde9bf272'}]
print(json.dumps([exact(r) for r in rows]))
