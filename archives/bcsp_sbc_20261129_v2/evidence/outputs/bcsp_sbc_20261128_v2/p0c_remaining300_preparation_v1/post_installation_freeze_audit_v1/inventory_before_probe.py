import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat
from pathlib import Path
import hashlib
root=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1')
qp=root/'SBC_P0c_remaining300_execution_request_mt93wz_v1.json'
assert qp.resolve(strict=True)==qp and qp.stat().st_size<=2097152
b=qp.read_bytes();assert hashlib.sha256(b).hexdigest()=='ca4191b6b92910377b489bcc86f117fa7c5d8a972e8af1ce7c0e9ef46fac0ff7'
q=json.loads(b);dirs=[str(root),str(root/'labels')]
expected=[q['bindings'][k]['path'] for k in ('worker','capture')]+[r['labels']['path'] for r in q['cases']]+[q['control_paths'][0]]
assert len(expected)==len(set(expected))==303

def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
allfiles=[];alldirs=[];metadata=[]
for s in dirs:
 p=clean(Path(s));t=p.lstat();assert stat.S_ISDIR(t.st_mode) and t.st_uid==1000
 alldirs.append(str(p));entries=list(p.iterdir());assert len(entries)<=310
 metadata.append(dict(path=str(p),mode=stat.S_IMODE(t.st_mode),uid=t.st_uid,mtime_ns=t.st_mtime_ns,entries=sorted(x.name for x in entries)))
 for p2 in entries:
  t2=p2.lstat();assert not stat.S_ISLNK(t2.st_mode)
  if stat.S_ISREG(t2.st_mode):allfiles.append(str(p2))
  else:assert stat.S_ISDIR(t2.st_mode) and str(p2) in dirs
assert sorted(allfiles)==sorted(expected) and sorted(alldirs)==sorted(dirs)
absent=['/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/authorization_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/runtime_v1.json']
for s in absent:assert not os.path.lexists(clean(Path(s))),s
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),directories=metadata,files=sorted(allfiles),absent=absent)))
