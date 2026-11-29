import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/utils/logger.py', 'bytes': 5048, 'sha256': '12e50962ca4594ddd573d9a76524ac912ddf55bfc297fa8008a30b20dca28e0c'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/utils/mamba_d22_geometry.py', 'bytes': 12533, 'sha256': '8b3b56344f7e9c97a3cd1ee141964bc7797faae4f094df9404dedaee07e6c804'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/utils/mamba_d3_contact.py', 'bytes': 11021, 'sha256': '10c5bb39a8cf3860ed28b65d2c9257ae1ff4e63c4b69228504dd663f0604e5cb'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/utils/misc.py', 'bytes': 12290, 'sha256': '3063afb490840dd417c2e0cc00f2d5fdfe49ba2074396099c39a112026906485'}]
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
