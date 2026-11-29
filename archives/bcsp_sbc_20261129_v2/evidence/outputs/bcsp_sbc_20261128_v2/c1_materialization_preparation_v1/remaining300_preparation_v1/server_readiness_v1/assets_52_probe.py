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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__080__random_2_8192.npz', 'bytes': 157157, 'sha256': 'dbef49f275af326946108c2f66f9eacf06c26cc306c2a001a043dd6c7197438b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__082__bilateral_8192.npz', 'bytes': 155912, 'sha256': '367aa2ec63d598393c97b4ac0d5ce63f29484e542566da1061b73371b52f8f86'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__082__frontoorbital_8192.npz', 'bytes': 156029, 'sha256': '8adeb574caaad40b8353dab9a6058c070fe9d77bdc7af6930e8f5aea7475e4b7'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__082__parietotemporal_8192.npz', 'bytes': 156320, 'sha256': 'db63903afcec49e81441cfea3b896d34eeb649789c8fb6f31e29f00c92a08ab2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__082__random_1_8192.npz', 'bytes': 156113, 'sha256': 'b75d3d90200861979eb477caf22642760704201d18c6eb2bd0ab333028453a9b'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__082__random_2_8192.npz', 'bytes': 157525, 'sha256': '524ff50786696d98019044faff5782bf4b1c086edda11602ed709179bb1a11ec'}]
print(json.dumps([exact(r) for r in rows]))
