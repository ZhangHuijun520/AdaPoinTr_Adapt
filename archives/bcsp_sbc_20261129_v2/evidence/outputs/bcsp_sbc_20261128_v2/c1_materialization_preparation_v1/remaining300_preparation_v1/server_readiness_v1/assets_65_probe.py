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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__112__parietotemporal_8192.npz', 'bytes': 157958, 'sha256': 'a0d9746f4585323a727dac200e7f38bad641478380a23bcbb42a0743c038ce58'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__112__random_1_8192.npz', 'bytes': 158448, 'sha256': '1af4e388bd5315ee796d8899b5b14e92163daff47198774340a9cbc9c8adaa94'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__112__random_2_8192.npz', 'bytes': 156617, 'sha256': '8a167c4aaaebb9f02b528382190f5b89894828f13f193a970ce60b01d7a61084'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__113__bilateral_8192.npz', 'bytes': 158592, 'sha256': '3b44445dd38594a4be29243a6af8fd3112aee5e6404748a21e49e208fc6397f4'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__113__frontoorbital_8192.npz', 'bytes': 156944, 'sha256': '3a37b8ccdcab436b999b6a723159fbacc080ad14f139c937e5243dea34659773'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__113__parietotemporal_8192.npz', 'bytes': 157637, 'sha256': 'd92ab80aeabfbe364fad4245175e94b9f9325814ea787165da2b40920f0c3376'}]
print(json.dumps([exact(r) for r in rows]))
