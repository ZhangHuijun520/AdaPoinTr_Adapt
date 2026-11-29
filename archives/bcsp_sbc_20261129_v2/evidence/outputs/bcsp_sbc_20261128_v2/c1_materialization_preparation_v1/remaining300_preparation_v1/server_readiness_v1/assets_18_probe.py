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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__004__random_1_8192.npz', 'bytes': 157593, 'sha256': '28c68edacee8aa400a8db415c06ffaffcf064686fce482d36e0348efc591faa3'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__004__random_2_8192.npz', 'bytes': 157903, 'sha256': 'dfdf3f6c14a2f776129461157de2e3b9cd37fef318e98adc7da29c5e00c5fa0c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__005__bilateral_8192.npz', 'bytes': 158039, 'sha256': '8894b05fa248c33c15153811270cdf1d85bf08ab5bb8411e92d84b4909a46611'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__005__parietotemporal_8192.npz', 'bytes': 156442, 'sha256': '004c2a5f707d44c3533de4753ebc7c20a5549d700c034ca9118a314490883425'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__005__random_1_8192.npz', 'bytes': 157581, 'sha256': '838f1cab017862da95e923eceb9680487aafb84249960308124f97a841c26a07'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldc_8192_seed0_v1/points/train__005__random_2_8192.npz', 'bytes': 157351, 'sha256': 'd983855205ae4cf74f15c9a236ea0403d065bdd0e230da331a16e81c4d238913'}]
print(json.dumps([exact(r) for r in rows]))
