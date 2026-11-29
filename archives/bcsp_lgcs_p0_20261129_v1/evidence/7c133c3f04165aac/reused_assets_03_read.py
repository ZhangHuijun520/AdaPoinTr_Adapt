import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
q=json.loads(b)
assert os.getuid()==q['identity']['uid'] and str(Path(sys.executable).resolve())==q['identity']['python_realpath']
rows=q['reused_assets'][16:24]
for r in rows:
 p=Path(r['path']);assert p.is_file() and p.resolve(strict=True)==p and not any(x.is_symlink() for x in (p,*p.parents))
 a=p.stat();h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 z=p.stat();assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
 assert z.st_size==r['bytes'] and h.hexdigest()==r['sha256'],str(p)
print(json.dumps(dict(verified=rows)))
