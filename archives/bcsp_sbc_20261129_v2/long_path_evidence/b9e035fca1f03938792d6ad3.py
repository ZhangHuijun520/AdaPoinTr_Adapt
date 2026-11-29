import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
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
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_native525_20261129_v1');p=clean(root/'SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json');s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==71283
b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='9b213907aa9e2dc1b6924e5c3c4687a666bed50758d1cfd6f9a18765db51d6b0';q=json.loads(b)
st=root.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==1000
files=[q['bindings'][k] for k in ('worker','scope','matrix')]+[dict(path=q['control_paths'][0],bytes=len(b),sha256=hashlib.sha256(b).hexdigest())]
assert len(files)==len({r['path'] for r in files})==4
assert sorted(str(p) for p in root.iterdir())==sorted(r['path'] for r in files)
observed=[exact(r) for r in files];assert all(r['uid']==1000 and r['nlink']==1 and r['mode']==420 for r in observed)
absent=q['control_paths'][1:]+[q['output']]
for x in absent:assert not os.path.lexists(clean(x))
assert q['status']=='AWAITING_EXPLICIT_USER_AUTHORIZATION' and not q['execution_authorized']
assert q['cross_device_protocol_deviation']['accepted'] and not q['cross_device_protocol_deviation']['original_training_to_inference_same_GPU_criterion_met']
print(json.dumps(dict(root=str(root),root_uid=st.st_uid,root_mode=stat.S_IMODE(st.st_mode),root_mtime_ns=st.st_mtime_ns,files=observed,subdirectories=[],absent=absent)))
