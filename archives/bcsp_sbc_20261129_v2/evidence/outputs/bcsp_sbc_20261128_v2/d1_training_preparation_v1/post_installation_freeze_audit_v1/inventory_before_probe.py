import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
root=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1')
def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
clean(root);st=root.lstat();assert stat.S_ISDIR(st.st_mode) and st.st_uid==1000
qp=clean(root/'SBC_R_D_FC780_execution_request_mt93wz_v1.json')
assert qp.stat().st_size<=2097152
b=qp.read_bytes();assert hashlib.sha256(b).hexdigest()=='8c4e9a17c9d0458bf8c781f84615dc9f0e9f5d959d430ad6e2838e12bf695dff'
q=json.loads(b)
expected=[q['bindings'][k]['path'] for k in ('worker','core','adapter','contract','order','initial','assets','lambdas','group_budget')]+[q['control_paths'][0]]
assert len(expected)==len(set(expected))==10
entries=list(root.iterdir());assert len(entries)==10
files=[]
for p in entries:
 s=clean(p).lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_nlink==1
 files.append(str(p))
assert sorted(files)==sorted(expected)
absent=['/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_R_D_FC780_mt93wz_v1', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/R_D_authorization_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/R_D_runtime_v1.json']
for s in absent:assert not os.path.lexists(clean(Path(s)))
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),root=str(root),root_uid=st.st_uid,root_mode=stat.S_IMODE(st.st_mode),root_mtime_ns=st.st_mtime_ns,files=sorted(files),subdirectories=[],absent=absent)))
