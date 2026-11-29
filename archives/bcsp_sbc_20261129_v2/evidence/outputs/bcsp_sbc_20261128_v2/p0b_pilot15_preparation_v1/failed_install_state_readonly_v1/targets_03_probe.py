import socket,os
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'member': 'labels/train__019__random_1_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__019__random_1_labels.npz', 'bytes': 76817, 'sha256': '3100c01228df113ae7f2152e38615f9b88c0bf6e9130250e74ce5079217245a7'}, {'member': 'labels/train__021__random_1_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__021__random_1_labels.npz', 'bytes': 77146, 'sha256': '34350cc4760786effea485d4cc6908bcd096fffd85bc718ddde53fac30ca5991'}, {'member': 'labels/train__023__random_2_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__023__random_2_labels.npz', 'bytes': 78381, 'sha256': '782549f03e98e41547324e6583220dd13f2d3b8dcb0b61f1be9e8c72596e2932'}, {'member': 'labels/train__024__random_2_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__024__random_2_labels.npz', 'bytes': 75765, 'sha256': 'e693cbce9ad15e9e271b46dbeb2fdc19b11186be55fe52070ba0a1c3e752b03d'}, {'member': 'labels/train__025__random_2_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__025__random_2_labels.npz', 'bytes': 74115, 'sha256': 'c5c34df313d98ae5be9e698efdf57be62650c453fb0d54aa525774a121015902'}];out=[]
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
