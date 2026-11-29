import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lqi_cuda_20261111_v1/bcsp_lqi_factory_v1.py', 'bytes': 3864, 'sha256': '56d4cbe89660106f255a0d58e28c7cbaf38374c7788219d5a21779bd97aaf106'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/bcsp_oasg_head_v1.py', 'bytes': 2508, 'sha256': 'ee92fbca3ee04bfde3c2921526bef640ca6151354acfa64029beb84b6c7b5d93'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_seed2_b_d_20261124_v1/bcsp_oasg_entry_seed2_v1.py', 'bytes': 9891, 'sha256': 'ef64b942396ab7ba52b3cd7aa4ab41e2b0f77dceda3a6832cd086b4312f3c15f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_scq_cuda_20261113_v1/bcsp_scq_factory_v1.py', 'bytes': 14176, 'sha256': 'fe5f7229aa40ba2b7e599c2bea32982f6bb33cf5f1db115b222a581c1d4af1c5'}]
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
