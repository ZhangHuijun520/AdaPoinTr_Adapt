import os,socket,sys
assert (socket.gethostname(),os.getuid(),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0',1000,'3.10.20')
import json,hashlib,stat
from pathlib import Path
def clean(p):
 p=Path(p);assert p.is_absolute() and '..' not in p.parts and not any(x.is_symlink() for x in (p,*p.parents));return p
def exact(r):
 p=clean(r['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 return dict(r,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode),mtime_ns=s.st_mtime_ns)
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_remaining300_20261129_v1')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_C1_remaining300_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==465774 and hashlib.sha256(b).hexdigest()=='92577820b15859ca4518539939e98109ca993f1e6253552616c48deee4da4b93';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_C1_remaining300_vtsubp_transport_v1.tar.gz', 'bytes': 22549380, 'sha256': '398c108cb5ada3dd36a8ca9569606b2c287bda2137b5ac27cc7ae865efb67586'}, {'path': '/home/jovyan/SBC_C1_remaining300_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 114, 'sha256': '741030e9668cd86917633857b8c3ddb32bbb480b4449c2e4a877a8bfda147a27'}, {'path': '/home/jovyan/SBC_C1_remaining300_vtsubp_transport_v1.tar.gz.size', 'bytes': 10, 'sha256': 'e23b766820e668efbd478acceb4281aa38f033b1304c1b905678d0f67d73bcb1'}]
print(json.dumps([exact(r) for r in rows]))
