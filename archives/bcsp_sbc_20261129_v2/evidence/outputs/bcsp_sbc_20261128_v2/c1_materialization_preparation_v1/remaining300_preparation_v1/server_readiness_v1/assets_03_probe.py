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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__022__random_2_8192.npz', 'bytes': 157596, 'sha256': '89de994ea3b7c1f1230298fd4f92e5539b2a6c9fcef87fdaa29d5053463a0949'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__023__random_2_8192.npz', 'bytes': 158413, 'sha256': '98f9aa6669b69123dd3440125bc625e35115b0bab820188700c37733c41f2787'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__024__random_2_8192.npz', 'bytes': 157781, 'sha256': '34c820b91e30226f8231eac8529f1079660c16e9e1dcba5273b7bb4c6c3a0b54'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_C_seed2026112101_a7jkrj_v1/ckpt-last.pth', 'bytes': 478859115, 'sha256': 'd75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_f0_cuda_20261110_v1/bcsp_mamba_encoder_v1.py', 'bytes': 3546, 'sha256': '5c5d32ccaead239ca4db542a8041f0f81ac1596e8f5c6519788a879642111bd8'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_f0_cuda_20261110_v1/bcsp_p1_model_factory_v1.py', 'bytes': 4396, 'sha256': '59ce47093ce97c217dfe46d7075e460e798fe552adaeec54740c75d84ce405e4'}]
print(json.dumps([exact(r) for r in rows]))
