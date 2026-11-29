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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__078__parietotemporal_8192.npz', 'bytes': 156708, 'sha256': '3f46e26b1e0ec43ed07b1c5b37d4c66fb76a5c89440ce662e36bb0e51188dbf7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__078__random_1_8192.npz', 'bytes': 157775, 'sha256': 'a74d1c928cf94fbc19e60c5c098c7a29ae9cecaf53163c41d2e860b4247158e3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__078__random_2_8192.npz', 'bytes': 157272, 'sha256': '2e12132d4b8b26339b85c184c6c1066af72a482d880eeb551f6a1ea30f1354af'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__079__bilateral_8192.npz', 'bytes': 157940, 'sha256': '6f5d490fab13ceb095d294ac59ea7f9352d0520cfeb7aa493d9884b93de3219d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__079__frontoorbital_8192.npz', 'bytes': 156059, 'sha256': '1031d5ac318db0a168aacd2559fd9b3c3113122b8f12d0d2e849307e6a2ddeb6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__079__parietotemporal_8192.npz', 'bytes': 156740, 'sha256': '291bb4fe766f913e6834433d3dba2b947c62b9c45ef38fba6caf87e695f44ea8'}]
print(json.dumps([exact(r) for r in rows]))
