import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot15_entry_v1.py', 'bytes': 7891, 'sha256': '05cdfc29a148db27985305808903717f9be36cdf06b27f52333b53d95f4bc8b4', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot_support_v1.py', 'bytes': 3102, 'sha256': 'ce0db7b1bc2e3d6b4a9b8b59c714523df39514f7b771f3eab6c8007caa90d13b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/bcsp_sbc_fc_v2.py', 'bytes': 7870, 'sha256': '58bded1ad11a9ee224cfeb186d204a08674523aabfd498ffb6e19c2ba29528e4', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/oasg_sf_native_v2.py', 'bytes': 21010, 'sha256': '0d1f30ac43fb6b5002429100bafd54e117156f9a40989e153aaf3da4c7c9a3d5', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/rbss_prefix16_v1.py', 'bytes': 17030, 'sha256': '1541ed8b285a8088afc0dd9c0f9b40ca0245bf5fdca3ce4674bd2ad6b18469ad', 'kind': 'installed'}];out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
