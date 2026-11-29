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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__031__bilateral_8192.npz', 'bytes': 158151, 'sha256': '0172aed7b4fd2ae5fc34792f83bf089ab9cd5a789dedb0b364da384c368eb222'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__031__frontoorbital_8192.npz', 'bytes': 156010, 'sha256': '09fafa76c51d9abe1713f46da117f56dd610a6f44f56b84a1aa98a2b1f3f6c83'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__031__parietotemporal_8192.npz', 'bytes': 155732, 'sha256': '992c24f2ff3c013b46b9bdc7f3fdcdd1f0ca8f952870ae57893f592f3cb8ecff'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__031__random_1_8192.npz', 'bytes': 156881, 'sha256': '6097f4b85c8214c9da3329de20601c3c19de3ff7888a210a4b3d52851963558a'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__031__random_2_8192.npz', 'bytes': 157407, 'sha256': 'efd805e8ae18ccfc6e6c2d234d62e7adc195a065df95e86ba00c5f97bba60ee2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__033__bilateral_8192.npz', 'bytes': 157172, 'sha256': 'b00d55872e209a1e02cd9a795e1b3bc10dc5dbad0d312ea3f7d412924f5cf32e'}]
print(json.dumps([exact(r) for r in rows]))
