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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__060__random_2_8192.npz', 'bytes': 156726, 'sha256': '19dd93314737efd0f0d1de926ca0071da52d24897851b9d06c77e35db34405be'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__062__bilateral_8192.npz', 'bytes': 157857, 'sha256': '5475162a7a52c4b3d5411152a49412596d61c5607ec5883a9c04b814da101a26'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__062__frontoorbital_8192.npz', 'bytes': 156798, 'sha256': 'c795104bc863bcc77b9f65a6a6791af6678ee5b1473ddd705fcdde8ea6e4baa6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__062__parietotemporal_8192.npz', 'bytes': 157329, 'sha256': 'cfabf304317df6e2f3e27c40851599058fbc3447e379d9bb5201c759e365a4af'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__062__random_1_8192.npz', 'bytes': 158377, 'sha256': '3ad3e3d2a1f4d8ba8c78b7f42a8d5b14a45732fbf5ef8f26c757c1beb110130f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__062__random_2_8192.npz', 'bytes': 158290, 'sha256': 'b0c207e6a647c65b3692b22ff5299b5047ad16ce29c5ae3a38997cfc3bbd3a59'}]
print(json.dumps([exact(r) for r in rows]))
