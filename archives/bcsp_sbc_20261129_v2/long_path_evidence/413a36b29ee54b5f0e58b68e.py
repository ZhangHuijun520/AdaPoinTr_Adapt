import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat
from pathlib import Path
root=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2');dirs=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2'];expected=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/sbc_constructor_adapter_v1.py', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/SBC_P0b_pilot15_execution_request_mt93wz_v2.json']
def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
allfiles=[];alldirs=[];metadata=[]
for s in dirs:
 p=clean(Path(s));t=p.lstat();assert stat.S_ISDIR(t.st_mode) and t.st_uid==1000
 alldirs.append(str(p));entries=list(p.iterdir());assert len(entries)<=32
 metadata.append(dict(path=str(p),mode=stat.S_IMODE(t.st_mode),uid=t.st_uid,mtime_ns=t.st_mtime_ns,entries=sorted(x.name for x in entries)))
 for p2 in entries:
  t2=p2.lstat();assert not stat.S_ISLNK(t2.st_mode)
  if stat.S_ISREG(t2.st_mode):allfiles.append(str(p2))
  else:assert stat.S_ISDIR(t2.st_mode) and str(p2) in dirs
assert sorted(allfiles)==sorted(expected) and sorted(alldirs)==sorted(dirs)
absent=['/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/authorization_v2.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/runtime_v2.json']
for s in absent:assert not os.path.lexists(clean(Path(s))),s
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),directories=metadata,files=sorted(allfiles),absent=absent)))
