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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__091__random_2_8192.npz', 'bytes': 156785, 'sha256': '71b96d2460702cc6f42ff76e45479a6e31040550a54236c9e402a8e321c14b5e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__092__bilateral_8192.npz', 'bytes': 158684, 'sha256': '216071cc614f5049c37c441b6a6c127ead9b57911376e4554d5a37c0c2a11d85'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__092__frontoorbital_8192.npz', 'bytes': 156878, 'sha256': 'e8efd74816f07de30dbdba2bc4c4809151968d9fc5bcd8434d443228455ea12b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__092__parietotemporal_8192.npz', 'bytes': 155714, 'sha256': '4ee8f37622530b1369a3de3ba46e69b70d1963b2a3367a76235c275f266a06ff'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__092__random_1_8192.npz', 'bytes': 156005, 'sha256': '227794e9820aa06d7ba3802af258330c014dbfb1f60fce4246aad122589aa5b6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__092__random_2_8192.npz', 'bytes': 158287, 'sha256': 'aa46f6807cfb89a314cacdb9be76cac9ba6e29ccf1b592d5e575510f46ebccf7'}]
print(json.dumps([exact(r) for r in rows]))
