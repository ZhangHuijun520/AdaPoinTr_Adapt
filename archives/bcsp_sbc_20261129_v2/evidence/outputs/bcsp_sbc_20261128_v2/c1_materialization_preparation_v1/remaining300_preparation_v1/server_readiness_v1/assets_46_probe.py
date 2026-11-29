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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__069__random_1_8192.npz', 'bytes': 157919, 'sha256': '551573b3efc88f402e5f268f032fb98b86f49255dfd0d314abc0d4014119b04e'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__069__random_2_8192.npz', 'bytes': 158890, 'sha256': '665c70cd7509f1bb558b5c660c30118721dc7da93bfd6be4ba743a0f0d0e9b19'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__071__bilateral_8192.npz', 'bytes': 156582, 'sha256': 'ad1c23ead4fc088344131550eb8352f0da7b21c8d7b6113db1793a060e30da40'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__071__frontoorbital_8192.npz', 'bytes': 155524, 'sha256': '565188c78906831eaa65873e3b5f70732b0c52cd64770095543e680fd4d58208'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__071__parietotemporal_8192.npz', 'bytes': 158241, 'sha256': '846f6e17db75a32adb813e4b8fa1f6b9eec68b82a8383df737ec8650701025d6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__071__random_1_8192.npz', 'bytes': 157421, 'sha256': '279a4db27edf7f2532a95544bac38d24b4b93647b15b04c9a83285ad6ed161be'}]
print(json.dumps([exact(r) for r in rows]))
