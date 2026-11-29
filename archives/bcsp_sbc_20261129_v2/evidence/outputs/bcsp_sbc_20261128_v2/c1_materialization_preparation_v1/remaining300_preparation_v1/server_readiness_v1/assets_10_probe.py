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
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_foldC_training_20261113_v1/manifest_8192.jsonl', 'bytes': 427975, 'sha256': 'f94dbe21cb9e406db49a51f6578496db3228d783f15c07b28e3d8ae234a33758'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_cuda_20261122_v1/bcsp_scq_prime_entry_v1.py', 'bytes': 4570, 'sha256': '7489645de3adaaf3c6a7e03f9eb79177e0b22810358975ae5d9230f0f2afdefd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_cuda_20261122_v1/bcsp_scq_prime_seeded_parent_v1.py', 'bytes': 4461, 'sha256': '69bfbf311e6b22e5e09ce45927ac784abfb184a0fd4e6054dff3820a69fa5250'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_foldC_training_20261122_v1/bcsp_scq_prime_runtime_v1.py', 'bytes': 11729, 'sha256': '09973e15bfebe820f39bed550b809e814a4b14c022b22863946ad25f3c5dd292'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/r1b_pointnet2_cp310_b5ceb6d_v2_20261018/provider/pointnet2_ops/__init__.py', 'bytes': 123, 'sha256': 'd8a0921aeb90349a0659799a22ccf00ccd31707b226426ff4118eeb65ae0ada2'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/r1b_pointnet2_cp310_b5ceb6d_v2_20261018/provider/pointnet2_ops/_ext.cpython-310-x86_64-linux-gnu.so', 'bytes': 301640, 'sha256': 'e70d00108bacba4a905dc011f4b8c4868f06ec2d44d8e322148e2e452578fbb5'}]
print(json.dumps([exact(r) for r in rows]))
