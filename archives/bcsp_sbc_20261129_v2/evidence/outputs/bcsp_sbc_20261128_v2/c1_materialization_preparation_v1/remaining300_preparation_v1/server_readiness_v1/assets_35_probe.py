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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__046__parietotemporal_8192.npz', 'bytes': 155767, 'sha256': 'ebfc38323377a002c138edb580aba653b850545dea1c17067c9d452864dcdd77'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__046__random_1_8192.npz', 'bytes': 157372, 'sha256': 'ea8a93c8ea08302cba8f0b3ebc0f73f4aafe33249c3d7106be7feba11be96cd7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__046__random_2_8192.npz', 'bytes': 158233, 'sha256': '8b409abdaefbd3f0e1c47c2c5baec61a1ff26827e8de5bcfca442265a2b6bba1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__049__bilateral_8192.npz', 'bytes': 158094, 'sha256': 'fd7ad77bd8f47ab885226d6b1ed5f93616ac3cfe3e6ab81cb6cbef6fbdb5ffea'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__049__frontoorbital_8192.npz', 'bytes': 157182, 'sha256': 'cb8d4790f7634c2bdcfa524314392a787238b765f8915dc4efcfe60bf67ec074'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__049__parietotemporal_8192.npz', 'bytes': 157673, 'sha256': '4bdeb81d424270bb74c6cc583684c85e997d6210acfd155a0084d6783038dc4a'}]
print(json.dumps([exact(r) for r in rows]))
