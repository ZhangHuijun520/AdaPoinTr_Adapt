import socket,os
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'member': 'sbc_pilot15_entry_v1.py', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot15_entry_v1.py', 'bytes': 7891, 'sha256': '05cdfc29a148db27985305808903717f9be36cdf06b27f52333b53d95f4bc8b4'}, {'member': 'sbc_pilot_support_v1.py', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot_support_v1.py', 'bytes': 3102, 'sha256': 'ce0db7b1bc2e3d6b4a9b8b59c714523df39514f7b771f3eab6c8007caa90d13b'}, {'member': 'bcsp_sbc_fc_v2.py', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/bcsp_sbc_fc_v2.py', 'bytes': 7870, 'sha256': '58bded1ad11a9ee224cfeb186d204a08674523aabfd498ffb6e19c2ba29528e4'}, {'member': 'oasg_sf_native_v2.py', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/oasg_sf_native_v2.py', 'bytes': 21010, 'sha256': '0d1f30ac43fb6b5002429100bafd54e117156f9a40989e153aaf3da4c7c9a3d5'}, {'member': 'rbss_prefix16_v1.py', 'target': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/rbss_prefix16_v1.py', 'bytes': 17030, 'sha256': '1541ed8b285a8088afc0dd9c0f9b40ca0245bf5fdca3ce4674bd2ad6b18469ad'}];out=[]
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
