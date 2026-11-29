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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__101__random_1_8192.npz', 'bytes': 156740, 'sha256': '51cc3a9dd4324b3a9923743f32c8a83d225a75be8f75cf11b3775a5b3e6d6c77'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__101__random_2_8192.npz', 'bytes': 157723, 'sha256': '764d20bc7c690e70839ea5a840c653317f6aef76066a272a1574de385c4dc9e1'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__102__bilateral_8192.npz', 'bytes': 156721, 'sha256': 'bdf7b3d4479955451367339506ca7b829d764f17b47405eb772dd25a0e7726f2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__102__frontoorbital_8192.npz', 'bytes': 157093, 'sha256': '6dc99504e85e579c118d3b7701c5632bdb25019c9477c6940d9515b92830ddbc'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__102__parietotemporal_8192.npz', 'bytes': 157196, 'sha256': 'a5ee9d57f325f801697321a5a661c8d181bcb0514113da903834d83b7e0f045d'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__102__random_1_8192.npz', 'bytes': 157257, 'sha256': '7cf1a23bb7a3b484b47195ab0e88baa2375303e3a8818762df19e0d38114ebe4'}]
print(json.dumps([exact(r) for r in rows]))
