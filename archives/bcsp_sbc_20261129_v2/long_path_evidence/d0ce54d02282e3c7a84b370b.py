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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v2')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_C1_pilot15_execution_request_vtsubp_v2.json');b=p.read_bytes();assert len(b)==67460 and hashlib.sha256(b).hexdigest()=='df00f343790e8a668816d47fee3d4bdcdb5d87da6b20c5a5002a28a8c3c32a8d';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v2.tar.gz', 'bytes': 18545, 'sha256': '39209bc66e13da90092b7b338a3f6347ccff65e3647053c04ef774048e24ffd8'}, {'path': '/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v2.tar.gz.sha256', 'bytes': 109, 'sha256': 'b2fdbe8aba079d4d0c62b80030b5b5701015fd6eb14b5eef9e49f7162175c117'}, {'path': '/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v2.tar.gz.size', 'bytes': 7, 'sha256': 'f6b7032bb5ff14b7793b84c0c292928775b6db0d0b3fda4f36e6aeafbb98be12'}]
print(json.dumps([exact(r) for r in rows]))
