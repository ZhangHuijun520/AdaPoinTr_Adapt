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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__087__parietotemporal_8192.npz', 'bytes': 157094, 'sha256': '46f24dec136df5f976f8f54a21406919efdd8162dbb7ede514f72664dc9fbadc'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__087__random_1_8192.npz', 'bytes': 156108, 'sha256': '4ea9a0d41606e256751132592a4fe16301db1d27076e7431fde48de5bb7d90a1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__087__random_2_8192.npz', 'bytes': 158550, 'sha256': '048e92d7bed154d9efc96c2612641c4b723e29fae2725deffd0310c48097a9a4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__089__bilateral_8192.npz', 'bytes': 158355, 'sha256': 'b75b001b89fc69756faf3ddab83ef1fedf006fb93c6d80f73348acb8f720856c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__089__frontoorbital_8192.npz', 'bytes': 155657, 'sha256': 'fa291a1bce06beae5529b43a574be780ca76546589072e562053707a096f19c9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__089__parietotemporal_8192.npz', 'bytes': 157756, 'sha256': 'a99b89b5dcf82fb439fbc4439575e93923167e5680507027bd52dc17e84bb3b7'}]
print(json.dumps([exact(r) for r in rows]))
