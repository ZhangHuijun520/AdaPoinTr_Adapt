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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__052__random_2_8192.npz', 'bytes': 156842, 'sha256': 'ef8d277b45961e1d830650972ac75acf38b26da13f22774ac321adc1192929bc'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__054__bilateral_8192.npz', 'bytes': 157363, 'sha256': '0f69ec2d5bb0790dc8707fbedad29943b4b88519d7110728adfd12c66da1d3dc'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__054__frontoorbital_8192.npz', 'bytes': 155907, 'sha256': '47c7cc01c3b4de51d92b9d11a6f12eeebc3f1685dbe0c43391e6fecd3d574ef3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__054__parietotemporal_8192.npz', 'bytes': 157683, 'sha256': '3cf422a00e42bfb604c92313fbde53e48fd6801761b66618c8863a63e0cde845'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__054__random_1_8192.npz', 'bytes': 157247, 'sha256': '1534f6b58e069ba8e07cb46103aa733104fd425b986b580931180054a7649dbb'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__054__random_2_8192.npz', 'bytes': 157546, 'sha256': '8e3a3c7a24f96dbd3954c832978888ad3dfaaf5848124527c472e03e83c11ef0'}]
print(json.dumps([exact(r) for r in rows]))
