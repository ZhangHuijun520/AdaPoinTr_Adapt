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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__002__frontoorbital_8192.npz', 'bytes': 155959, 'sha256': '4af9a40dde485d2867f14708af00713e312fbc0dfd61a23d466b52d4e1778dd7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__002__parietotemporal_8192.npz', 'bytes': 157001, 'sha256': 'd72ea9a5d2bd47b6c692fa11bd5841abd93f6b712cc519f17331ab569b1744ab'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__002__random_1_8192.npz', 'bytes': 157511, 'sha256': '8ca212ef49f38380101f5590d9b3c9b881c1ccfa5ee1359c8211ac39847d5dd9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__002__random_2_8192.npz', 'bytes': 156425, 'sha256': '30943fa66e8fdb47e6cc197a8d4714cc6e7531609dc526228a612d51c3394e37'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__004__frontoorbital_8192.npz', 'bytes': 156500, 'sha256': 'fa2386b55cb32dd96643f791b5ba95c72bd5afbee58a05a7276911b1270cb769'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__004__parietotemporal_8192.npz', 'bytes': 156420, 'sha256': 'f77a6cd59e9aa34a93ed8f2bb75bca441c76ea6fb36f57940b9274bf210fdb90'}]
print(json.dumps([exact(r) for r in rows]))
