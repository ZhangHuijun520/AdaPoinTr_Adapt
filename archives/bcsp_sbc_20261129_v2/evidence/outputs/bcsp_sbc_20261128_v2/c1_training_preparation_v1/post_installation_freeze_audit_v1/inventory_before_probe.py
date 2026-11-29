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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1')
assert str(Path(sys.executable).resolve())=='/opt/conda/envs/adapointr-mamba/bin/python3.10'
p=clean(root/'SBC_R_C_FC780_execution_request_vtsubp_v1.json');b=p.read_bytes();assert len(b)==403286 and hashlib.sha256(b).hexdigest()=='81a33d64b94d9315adb3c15673e853d8a15b187a74d35a50778f17049c0a0369';q=json.loads(b)
files=[q['bindings'][k] for k in ('worker','core','adapter','loss','contract','order','initial','assets','lambdas','group_budget')]+[dict(path=q['control_paths'][0],bytes=len(b),sha256=hashlib.sha256(b).hexdigest())]
assert len(files)==len({r['path'] for r in files})==11
observed=[exact(r) for r in files];assert all(r['uid']==1000 and r['nlink']==1 and r['mode']==420 for r in observed)
dirs=[root];dr=[]
for p in dirs:
 s=clean(p).lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==493
 dr.append(dict(path=str(p),uid=s.st_uid,mode=stat.S_IMODE(s.st_mode),mtime_ns=s.st_mtime_ns))
assert {str(p) for p in root.rglob('*')}=={r['path'] for r in files}
absent=q['control_paths'][1:]+[q['output']]
for x in absent:assert not os.path.lexists(clean(x))
assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
print(json.dumps(dict(files=observed,directories=dr,absent=absent)))
