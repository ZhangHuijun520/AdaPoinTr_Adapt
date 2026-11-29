import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__107__random_1_labels.npz', 'bytes': 76460, 'sha256': 'bf32fc12199cf2cc790a1e8586e3c0c37af93bd00cbe9fe57293025beb7b17a0', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__107__random_2_labels.npz', 'bytes': 76839, 'sha256': '92e99f9e68792a5598e6d8318c5f16f1416841fbe81483a019c4eefe15879a7c', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__bilateral_labels.npz', 'bytes': 79858, 'sha256': '4628d4beb80699adf1a0c3eae93a1e2293d7a628fed2d819bf3c0f2322530dd8', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__frontoorbital_labels.npz', 'bytes': 72726, 'sha256': 'e3b540ad47b276c59b541b3a9a06b640f00327fae1bdfe7dc854b7a23f362be3', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__109__parietotemporal_labels.npz', 'bytes': 76438, 'sha256': 'cc8cf227122abdbf57227482d21d59c1166b921ba843b07b0bdabb19e36a6d60', 'kind': 'installed'}];out=[]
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
