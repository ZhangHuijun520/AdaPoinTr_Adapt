import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__random_2_labels.npz', 'bytes': 79022, 'sha256': '0dd860470d1e0398565e3d971555cad69f6ef5fe1664277c33bf249e27f6de75', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__012__bilateral_labels.npz', 'bytes': 74719, 'sha256': '33a711c2a75d322ec2100c1fd7bf478e52d7a7697a486245643066f559214a90', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__012__frontoorbital_labels.npz', 'bytes': 70996, 'sha256': '31696922275d5d8c77b83558b5db5d65de783b88a415ced9f83ca43563fa0618', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__012__random_1_labels.npz', 'bytes': 77268, 'sha256': '4c066e1002d11efad9ac491d0039377613024571a6929e83434e0c8d0f1d866e', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__012__random_2_labels.npz', 'bytes': 73450, 'sha256': '4c4edc84b71d1f925d5e5753d19dfae1ef636b627fb37c5e493c445644aa8ad2', 'kind': 'installed'}];out=[]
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
