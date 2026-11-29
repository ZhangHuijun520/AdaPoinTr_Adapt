import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
q=json.loads(b)
roots=[Path(q['output']),Path(q['launcher_evidence_root'])]
rows=[];dirs=[]
for root in roots:
 assert root.resolve(strict=True)==root and not any(p.is_symlink() for p in (root,*root.parents))
 todo=[root]
 while todo:
  p=todo.pop();dirs.append(str(p));children=list(p.iterdir());assert len(children)<=64
  for p in children:
   a=p.lstat();assert not stat.S_ISLNK(a.st_mode)
   if stat.S_ISDIR(a.st_mode):todo.append(p);continue
   assert stat.S_ISREG(a.st_mode);h=hashlib.sha256()
   with p.open('rb') as f:
    for b in iter(lambda:f.read(1048576),b''):h.update(b)
   z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
   rows.append(dict(path=str(p),bytes=z.st_size,sha256=h.hexdigest()))
  assert len(rows)+len(dirs)+len(todo)<=64
print(json.dumps(dict(files=rows,directories=dirs,server_writes=0)))
