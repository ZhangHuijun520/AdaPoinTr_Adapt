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
rows=[{'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/timm-1.0.27.dist-info/METADATA', 'bytes': 40196, 'sha256': 'b6ecaedbcaea5d0d5e431983c3df8e05113a51a2dad062e51dab0500ac6f2bb4'}, {'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/torch-2.4.1+cu118.dist-info/METADATA', 'bytes': 26707, 'sha256': '11606497a9792f0d040ad062064ee1c024dde8b10fc38bed361134d0b7ec429a'}, {'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/torch/version.py', 'bytes': 248, 'sha256': 'b10649fd636e7404398d608b84a2cacc6645e3952f043b439d4c50c95a26a1b5'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/sbc_C_constructor_adapter_v1.py', 'bytes': 2770, 'sha256': 'c4b7f4bc9d9602a7633f70293d86b44984e95609a52997a8609d2795adebdff3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/C1_pilot15_scope_v1.json', 'bytes': 27409, 'sha256': '62db1d35cc8eed469a572e1ff60151e869fedd649b8dc2c25a469b496e1d1903'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1/labels/train__000__bilateral_labels.npz', 'bytes': 76134, 'sha256': 'fabede6e1e970e151f983e3ad17951668fff8e3f49f5399c801bcc4e4b0759a5'}]
print(json.dumps([exact(r) for r in rows]))
