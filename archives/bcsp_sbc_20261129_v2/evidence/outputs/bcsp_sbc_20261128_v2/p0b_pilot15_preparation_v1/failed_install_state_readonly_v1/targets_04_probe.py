import socket,os
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'member': 'SBC_P0b_pilot15_execution_request_mt93wz_v1.json', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/SBC_P0b_pilot15_execution_request_mt93wz_v1.json', 'bytes': 37509, 'sha256': '69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f'}];out=[]
for r in rows:
 p=Path(r['target']);v=dict(target=r['target'],member=r['member'])
 try:
  t=p.lstat();linked=any(x.is_symlink() for x in (p,*p.parents))
  v.update(exists=True,regular=stat.S_ISREG(t.st_mode),linked_component=linked,bytes=t.st_size)
  if v['regular'] and not linked:
   assert t.st_size<=131072
   with p.open('rb') as f:b=f.read(131073)
   assert len(b)==t.st_size;v['sha256']=hashlib.sha256(b).hexdigest()
   v['matches_frozen']=len(b)==r['bytes'] and v['sha256']==r['sha256']
 except FileNotFoundError:v.update(exists=False,matches_frozen=False)
 out.append(v)
print(json.dumps(out))
