import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__random_1_labels.npz', 'bytes': 76222, 'sha256': 'db666984a9db10a1b1391b874e5acd2fee42e8b28b077e2f9b80013c1f6d3818', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__random_2_labels.npz', 'bytes': 74280, 'sha256': '5eb038d1175ad14222d6105a65428053ecae649d0ebc5ec24cfb9c3951a98e64', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__036__bilateral_labels.npz', 'bytes': 77327, 'sha256': '8eddc0eebdbc70eca8eef3aac17ac40325b8f7b6b230757ddd3ca33bba05c419', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__036__frontoorbital_labels.npz', 'bytes': 72107, 'sha256': 'dac02c55cf1c0e1106f8e88332323e7dc789c15ce0aa18977dc2ffd40bb941fc', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__036__parietotemporal_labels.npz', 'bytes': 76136, 'sha256': '3536bd8230a422562db275ba5851de178d887046a201692431cd73c93e998540', 'kind': 'installed'}];out=[]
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
