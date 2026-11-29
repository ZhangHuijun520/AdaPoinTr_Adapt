import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
q=json.loads(b)
assert os.getuid()==q['identity']['uid'] and str(Path(sys.executable).resolve())==q['identity']['python_realpath']
root=Path(q['install_root']);assert root.resolve(strict=True)==root and not any(x.is_symlink() for x in (root,*root.parents))
todo=[root];rows=[];dirs=[]
while todo:
 d=todo.pop();dirs.append(str(d));children=list(d.iterdir());assert len(children)<=32
 for p in children:
  a=p.lstat();assert not stat.S_ISLNK(a.st_mode)
  if stat.S_ISDIR(a.st_mode):todo.append(p)
  else:
   assert stat.S_ISREG(a.st_mode);h=hashlib.sha256()
   with p.open('rb') as f:
    for block in iter(lambda:f.read(1048576),b''):h.update(block)
   z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
   rows.append(dict(path=str(p),bytes=z.st_size,sha256=h.hexdigest()))
 assert len(rows)+len(dirs)+len(todo)<=32
print(json.dumps(dict(files=sorted(rows,key=lambda x:x['path']),directories=sorted(dirs),request_sha256=hashlib.sha256(b).hexdigest(),request_pending=q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and q['execution_authorized'] is False,case_ids=[r['case_id'] for r in q['cases']],counts=q['counts'],identity=q['identity'])))
