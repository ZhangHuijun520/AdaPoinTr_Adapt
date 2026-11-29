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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__113__random_1_8192.npz', 'bytes': 156373, 'sha256': 'a5be0dc91d1140d669444060d75182ddc04000ac4e18e1fe2ceeb70fdf4adc45'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__113__random_2_8192.npz', 'bytes': 157591, 'sha256': '404694a6614ed0f331aeecac42b71b7ecbd27f8e607238d83efd4fcbe21fb570'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/completion.json', 'bytes': 246860, 'sha256': '6bd3fcff9e66b8b38ca86f9dea10ffeddb088eba42707876fbffb9f2944e25f5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__000__bilateral.npz', 'bytes': 504745, 'sha256': '1cccbbe5a1bc4fd8d856e454cf8d04554f5ab02e3cdb49f0d5058199a4fba0ab'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__002__bilateral.npz', 'bytes': 505249, 'sha256': '74c39cf12e94a0ec4f3a7a866ac3e7df09d39d2be44eca3faa71efb24520aa5d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__004__bilateral.npz', 'bytes': 504348, 'sha256': '7ec10c92d109924b31fdeb8ae5b5eef651a980bafc133b363f00d3b2ea06b5c7'}]
print(json.dumps([exact(r) for r in rows]))
