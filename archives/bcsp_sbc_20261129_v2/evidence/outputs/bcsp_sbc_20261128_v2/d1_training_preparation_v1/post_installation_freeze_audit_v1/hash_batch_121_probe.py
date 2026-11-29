import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__107__random_2_labels.npz', 'bytes': 76839, 'sha256': '92e99f9e68792a5598e6d8318c5f16f1416841fbe81483a019c4eefe15879a7c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__bilateral_labels.npz', 'bytes': 79858, 'sha256': '4628d4beb80699adf1a0c3eae93a1e2293d7a628fed2d819bf3c0f2322530dd8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__frontoorbital_labels.npz', 'bytes': 72726, 'sha256': 'e3b540ad47b276c59b541b3a9a06b640f00327fae1bdfe7dc854b7a23f362be3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__parietotemporal_labels.npz', 'bytes': 76438, 'sha256': 'cc8cf227122abdbf57227482d21d59c1166b921ba843b07b0bdabb19e36a6d60', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__random_1_labels.npz', 'bytes': 78523, 'sha256': 'e1dc85cc2be7fe34339695b487dc55a5d4ea2e644a8c5c4e56970676f6cdd4e5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__random_2_labels.npz', 'bytes': 77416, 'sha256': '8c7f8adc6514cccfd5055d077b4d39a2f9ad848bfc0ce65b57c1f2fa1d5f59b5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__110__bilateral_labels.npz', 'bytes': 76290, 'sha256': 'ec2fdb2b86f2560db97387dc882906593d2d82196f3b3afddb51ddf1597e8107', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__110__frontoorbital_labels.npz', 'bytes': 72810, 'sha256': '07b39d73db1759287657b4ef94ea5703d5d1aadb2d76a4531eb2b0fa94111fbb', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
