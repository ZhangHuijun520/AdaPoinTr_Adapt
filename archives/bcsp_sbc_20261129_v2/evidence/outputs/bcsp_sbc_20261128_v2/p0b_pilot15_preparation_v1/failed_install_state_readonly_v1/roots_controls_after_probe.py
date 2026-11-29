import socket,os
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat
from pathlib import Path
paths=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v1', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/authorization_v1.json', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/runtime_v1.json']
def info(s):
 p=Path(s);r=dict(path=s)
 try:
  t=p.lstat();r.update(exists=True,mode=stat.S_IFMT(t.st_mode),symlink=stat.S_ISLNK(t.st_mode),directory=stat.S_ISDIR(t.st_mode),bytes=t.st_size)
  linked=any(x.is_symlink() for x in (p,*p.parents));r['linked_component']=linked
  if r['directory'] and not linked:
   entries=list(p.iterdir());assert len(entries)<=64
   r['entries']=sorted(x.name for x in entries)
 except FileNotFoundError:r['exists']=False
 return r
print(json.dumps([info(s) for s in paths]))
