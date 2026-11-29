import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__parietotemporal_labels.npz', 'bytes': 74433, 'sha256': '6aeded62319b366a62b066d67c7b7aeae8aa54937bd48c596dc855b4db988bd8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__random_2_labels.npz', 'bytes': 78256, 'sha256': '3adc1308570e9da33144cf55e50520fcd5984511b4c51709410a41fcf4f9a926', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__021__bilateral_labels.npz', 'bytes': 76631, 'sha256': '9127735e10c28d3943db3ef68f1b87b6885dfbf3b1d7dde2788d0f285203b9dd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__021__frontoorbital_labels.npz', 'bytes': 72905, 'sha256': '0331ceeb1a3e3dc5c94aaaee49cd6c2d6b863c68a090853db440037dd395d415', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__021__parietotemporal_labels.npz', 'bytes': 74131, 'sha256': 'b10c91299d613ff6559d6efdc7a9ddf4f908ba129ca071924a783040571d1284', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__021__random_2_labels.npz', 'bytes': 77087, 'sha256': '52362bbd4e891b5b9bc3abfc28ece699b43697c3cd489d3e66b37ba184979df3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__bilateral_labels.npz', 'bytes': 78454, 'sha256': '58657df83cacec64ae9df5a65617a3b3ec1840d2608a026f09e9d2ce0c0a4d2e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__frontoorbital_labels.npz', 'bytes': 72431, 'sha256': 'ec2feb37bd6e99808fe7dc11f875a8e780a368721b6f36af6e27ee17c9674765', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
