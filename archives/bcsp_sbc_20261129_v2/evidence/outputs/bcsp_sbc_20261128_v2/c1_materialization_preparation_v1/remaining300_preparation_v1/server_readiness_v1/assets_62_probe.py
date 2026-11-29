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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__102__random_2_8192.npz', 'bytes': 157709, 'sha256': '85014e0f9af8c10aa5ffac4847bb64c4bc88012bc3a2ea24a5ff8982fa71912f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__109__bilateral_8192.npz', 'bytes': 158428, 'sha256': 'b0028251d0c8e6ab1022fb94ae3976a870aed1e6846f3bf8c2775df99a0b92b1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__109__frontoorbital_8192.npz', 'bytes': 155266, 'sha256': '39298db70b58787e9772ad72c36a72fe922c580a675f63fd8ed75db596212dbd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__109__parietotemporal_8192.npz', 'bytes': 157239, 'sha256': '1c1bc9f998ea18b082e326b1f2a85bfd87b10a996d24e2bcd012c3a2cbbb4669'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__109__random_1_8192.npz', 'bytes': 158103, 'sha256': '6d53189b67ec5b2e7619e0c5f1df2ca57ff80e1ae0c93ed2e997a274090cf6a0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__109__random_2_8192.npz', 'bytes': 157388, 'sha256': '9d52cae13062d65bc771e14f59402556caefac44de940d97d17202183ec54c68'}]
print(json.dumps([exact(r) for r in rows]))
