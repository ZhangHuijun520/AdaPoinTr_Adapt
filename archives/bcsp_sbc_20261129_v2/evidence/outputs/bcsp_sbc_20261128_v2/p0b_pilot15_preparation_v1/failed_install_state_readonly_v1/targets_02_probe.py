import socket,os
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'member': 'labels/train__009__frontoorbital_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__009__frontoorbital_labels.npz', 'bytes': 72479, 'sha256': 'f8d97b9db603544edf9d49245323acf95d9e7d9b64b367a67c45b3483a7eb174'}, {'member': 'labels/train__012__parietotemporal_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__012__parietotemporal_labels.npz', 'bytes': 74592, 'sha256': '0d4ce6ff4772b59a309953c624584c74e634ebd65a2d03fe1e127d96d95e8b9c'}, {'member': 'labels/train__013__parietotemporal_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__013__parietotemporal_labels.npz', 'bytes': 72251, 'sha256': 'c9775f8171daa0424098f5f95760ac198a251e2f34d8b0469f9f0787b272a01f'}, {'member': 'labels/train__017__parietotemporal_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__017__parietotemporal_labels.npz', 'bytes': 76562, 'sha256': '63c155d1e82e6a45f2deed242dfb7875565a25ef0607b9d7f2e26f2680c0a263'}, {'member': 'labels/train__018__random_1_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__018__random_1_labels.npz', 'bytes': 77079, 'sha256': '345519d8ee924ce191cd007ac9feff1fb247fb8ac481b356abf1e8a0150a64c9'}];out=[]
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
