import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__092__random_1_labels.npz', 'bytes': 71839, 'sha256': 'e4a9e8c915265ce3116ea17f67262727e7a1016f02d6efba61771d90527e2d0a', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__092__random_2_labels.npz', 'bytes': 78197, 'sha256': '2b32f2b7429c9ec38da1346f34908981dcd0c3ad58fc6d42289e900d6d6bc674', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__094__bilateral_labels.npz', 'bytes': 77224, 'sha256': '0d6df09d88d1d70946e88a7ce356d2904624bb9644d1b4f2fd1f9471e17aed27', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__094__frontoorbital_labels.npz', 'bytes': 72851, 'sha256': '981e3abe725deb77f086413e51027bcb2847daa7fa26f320e546e5b73e422a53', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__094__parietotemporal_labels.npz', 'bytes': 74806, 'sha256': '1b03f0959090bfacecad6e55565140282b8bdf18917819f3a173da459c87894f', 'kind': 'installed'}];out=[]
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
