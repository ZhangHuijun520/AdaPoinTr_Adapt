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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__055__bilateral_8192.npz', 'bytes': 156516, 'sha256': 'e80f2a1844f3290ad570d5f0828a803fd0454f7299d391747e83385595723e1a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__055__frontoorbital_8192.npz', 'bytes': 155120, 'sha256': '159890a7688fc7788887b5c9ba86473363461bf19f15589754a929aba77a6f47'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__055__parietotemporal_8192.npz', 'bytes': 156123, 'sha256': 'ae731c20b0f18c05e534438e0e1f51cc60f142f0cc3fa1d0e2fa3db483e490df'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__055__random_1_8192.npz', 'bytes': 158374, 'sha256': '8178acb0962f8c35c0064816b75c224f51566647445597b99a9f903e3aad83c0'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__055__random_2_8192.npz', 'bytes': 156853, 'sha256': '9032b2a60a54727656db73712186b44287d42a01f949ee97941004bda9a85018'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__056__bilateral_8192.npz', 'bytes': 158148, 'sha256': '1a6706e7f4a6e8770bb0914d738429ba095a4d027e1bfce4814f99c746a611b9'}]
print(json.dumps([exact(r) for r in rows]))
