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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__005__frontoorbital.npz', 'bytes': 501991, 'sha256': '677c8c0935de1d0987d86958887f6dbc09bd5eb4507e403c7277e21b49128b90'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__006__frontoorbital.npz', 'bytes': 501476, 'sha256': '2dc04eadb56fd201adc7e4e33d9a97d0851863dddf7d0d5a71d85fb1a858579c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__008__frontoorbital.npz', 'bytes': 502223, 'sha256': 'a98039373d72c14b1207188bcb11c856b1942202e6ae036b2aaa74289d8ecf74'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__009__parietotemporal.npz', 'bytes': 504732, 'sha256': 'ec119b7356f11517956041e54f9f146204427248d32ef6f528363542d9456472'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__010__parietotemporal.npz', 'bytes': 504456, 'sha256': '1af5a61d6545c62afbeb68bb8e9a479c5856a2e150c278ff36161aa5753be407'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__017__parietotemporal.npz', 'bytes': 502715, 'sha256': '1ac660fbfcdb47bafffb5d7691d0efcdd895c35afc95a0f35416fbbe6c3a0452'}]
print(json.dumps([exact(r) for r in rows]))
