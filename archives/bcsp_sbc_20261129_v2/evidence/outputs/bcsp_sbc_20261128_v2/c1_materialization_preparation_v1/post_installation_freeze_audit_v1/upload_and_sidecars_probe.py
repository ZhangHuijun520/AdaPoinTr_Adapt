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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_pilot15_20261129_v1')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_C1_pilot15_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==61058 and hashlib.sha256(b).hexdigest()=='08c5d8cb1cea0b9dd12050572f5be11a57511e18ceb91c94a583768b887f9375';q=json.loads(b)
rows=[{'path': '/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v1.tar.gz', 'bytes': 1153395, 'sha256': '358a640214ac7334e2f3f0b41e277ec41ed5f445b020d35a8744879bb6f82e9c'}, {'path': '/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v1.tar.gz.sha256', 'bytes': 109, 'sha256': '22ed34a37831a4a3828989916860ae4927776aa8d275d18386dbc21eddfbef08'}, {'path': '/home/jovyan/SBC_C1_pilot15_vtsubp_transport_v1.tar.gz.size', 'bytes': 9, 'sha256': '1f0264a61c5581245da2d5cc6f500af6816938f166f539b9b23293c18188558e'}]
print(json.dumps([exact(r) for r in rows]))
