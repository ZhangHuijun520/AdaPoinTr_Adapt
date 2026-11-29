import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_cuda_20261122_v1/bcsp_scq_prime_entry_v1.py', 'bytes': 4570, 'sha256': '7489645de3adaaf3c6a7e03f9eb79177e0b22810358975ae5d9230f0f2afdefd'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_cuda_20261122_v1/bcsp_scq_prime_seeded_parent_v1.py', 'bytes': 4461, 'sha256': '69bfbf311e6b22e5e09ce45927ac784abfb184a0fd4e6054dff3820a69fa5250'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_prime_foldC_training_20261122_v1/bcsp_scq_prime_runtime_v1.py', 'bytes': 11729, 'sha256': '09973e15bfebe820f39bed550b809e814a4b14c022b22863946ad25f3c5dd292'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/r1b_pointnet2_cp310_b5ceb6d_v2_20261018/provider/pointnet2_ops/__init__.py', 'bytes': 123, 'sha256': 'd8a0921aeb90349a0659799a22ccf00ccd31707b226426ff4118eeb65ae0ada2'}]
out=[]
for r in rows:
 p=Path(r['path']); item=dict(expected=r,exists=os.path.lexists(p))
 if p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)):
  a=p.stat();h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  b=p.stat();item.update(bytes=b.st_size,sha256=h.hexdigest(),stable=(a.st_ino,a.st_size,a.st_mtime_ns)==(b.st_ino,b.st_size,b.st_mtime_ns))
  item['match']=item['stable'] and item['bytes']==r['bytes'] and item['sha256']==r['sha256']
 else:item['match']=False
 out.append(item)
print(json.dumps(dict(files=out)))
