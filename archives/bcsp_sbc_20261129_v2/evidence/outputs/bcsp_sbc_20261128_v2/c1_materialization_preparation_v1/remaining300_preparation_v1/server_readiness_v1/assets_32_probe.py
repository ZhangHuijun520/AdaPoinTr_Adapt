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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__037__random_2_8192.npz', 'bytes': 157081, 'sha256': '3d47eecc0f38c043194ad52b397bf6b551bc53ad25add364a405173cea104fc9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__039__bilateral_8192.npz', 'bytes': 156335, 'sha256': '9e88cea3401d512663b198935d5fa42b7a03b8ab9bd646345d165e251edd9eee'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__039__frontoorbital_8192.npz', 'bytes': 156289, 'sha256': '0ce709a423273e042878768de6247951df07358b7cc2a19108abee22b006132e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__039__parietotemporal_8192.npz', 'bytes': 157523, 'sha256': 'c3ca06d187078c848ab7d8fa30c8392a26a5ba58eb8ecd314c54ba5d86742783'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__039__random_1_8192.npz', 'bytes': 158303, 'sha256': '9df2529a2aa324b6c47429bfe15a56a455a7408ffb6ac504969a02dc323e2a8a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__039__random_2_8192.npz', 'bytes': 158059, 'sha256': 'a53c32087b52fe7865fba86a855872cd02f569a385596841b97d558d4a67d697'}]
print(json.dumps([exact(r) for r in rows]))
