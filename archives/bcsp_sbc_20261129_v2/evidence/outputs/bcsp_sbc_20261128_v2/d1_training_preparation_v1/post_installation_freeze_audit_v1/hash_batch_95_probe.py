import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__frontoorbital_labels.npz', 'bytes': 70760, 'sha256': '0d20b08805df85fcb3b34529562f6f2992b30a07d8476c35914370a7172162d6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__parietotemporal_labels.npz', 'bytes': 73707, 'sha256': '250584cd6218edc5b418f7031b14194367ac215fcd416dd7679f9e6d91e58ef2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__random_1_labels.npz', 'bytes': 77905, 'sha256': 'bb1c400c3574c090b5e285ec0177ba31d541d2806561ef86da68b20afb467a55', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__random_2_labels.npz', 'bytes': 75899, 'sha256': 'e680f7cebaebf14127b36c0845422a240827040f71c7abdc19971df22a7ae67f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__bilateral_labels.npz', 'bytes': 78673, 'sha256': '2c9b08705a38c20c36c21e9bef0445d44714d5030a9d307385541a66083b5578', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__frontoorbital_labels.npz', 'bytes': 71593, 'sha256': '1cb600094a0cc55a25f6f9327d0f2a158f11f679dfb8997291ed1e135680a3e7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__parietotemporal_labels.npz', 'bytes': 74509, 'sha256': 'c0b9553533fa8d8dcc77671bbad4d07a03e70049e8f34476463fed3087a6f7f8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__random_1_labels.npz', 'bytes': 75255, 'sha256': '7e074913ea3342949b6d50c29686ab51b0159ee63a92f906bd701bc364a9e1dc', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
