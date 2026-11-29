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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__018__random_1.npz', 'bytes': 504610, 'sha256': '7d7c39cdbece8acc3becac5ba25cdf7e8a6ee6d9f4b64c6007834be5abfbe7e3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__019__random_1.npz', 'bytes': 503022, 'sha256': '3dacbade73137de3680de4f09a8a7f8298d0ee61ff4dc24cb8060c9f543c5f2d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__021__random_1.npz', 'bytes': 504037, 'sha256': '46e4745e9dd19b157dbfedaa4b4f94ffbaff62a4454ea04e9a2b3ec506a193e4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__022__random_2.npz', 'bytes': 504154, 'sha256': 'cafecb4784beb629ae04c968994acacda37c4dc5b931b499ccf1ddebf4c25f1e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__023__random_2.npz', 'bytes': 505322, 'sha256': 'b92d8ebde8313016774d94cec0e995d130170232ce67a8bb3d6e6859148bee85'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_C1_pilot15_vtsubp_v2/train__024__random_2.npz', 'bytes': 503162, 'sha256': '07dbd1da9d7fac7bcdefe0cde44b553a7ba1d2f1edd1ddb84f347766bfb5aabd'}]
print(json.dumps([exact(r) for r in rows]))
