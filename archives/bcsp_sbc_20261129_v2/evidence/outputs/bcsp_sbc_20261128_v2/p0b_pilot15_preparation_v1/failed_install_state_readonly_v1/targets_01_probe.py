import socket,os
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'member': 'labels/train__000__bilateral_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__000__bilateral_labels.npz', 'bytes': 76134, 'sha256': 'fabede6e1e970e151f983e3ad17951668fff8e3f49f5399c801bcc4e4b0759a5'}, {'member': 'labels/train__001__bilateral_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__001__bilateral_labels.npz', 'bytes': 75386, 'sha256': '2c08c6ec4adffd762d8259510cd26a145625f89c33b142d7d6646db7cede76d8'}, {'member': 'labels/train__002__bilateral_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__002__bilateral_labels.npz', 'bytes': 78781, 'sha256': 'f14dfb97f180f8aca53d88b7682ceb3432a5498096d7491aaf7f2202f4cfbc5f'}, {'member': 'labels/train__003__frontoorbital_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__003__frontoorbital_labels.npz', 'bytes': 73535, 'sha256': '556aec4a7dc93dae85489f9e87a3a688abc2d193416cf1bb5e26b6906792201b'}, {'member': 'labels/train__006__frontoorbital_labels.npz', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__006__frontoorbital_labels.npz', 'bytes': 70100, 'sha256': '476780f860acdc0f7146c68c1b5a940c417772ad342b13aaa57e8c7f31933f70'}];out=[]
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
