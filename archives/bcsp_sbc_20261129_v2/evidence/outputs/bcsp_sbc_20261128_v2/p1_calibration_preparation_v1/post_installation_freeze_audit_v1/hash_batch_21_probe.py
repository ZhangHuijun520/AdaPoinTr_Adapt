import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__frontoorbital_labels.npz', 'bytes': 71896, 'sha256': '1e01fce36ef4bd631cf53b8f3bc2906445777c1159018ba1042953ea36b90d35', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__021__frontoorbital_labels.npz', 'bytes': 72905, 'sha256': '0331ceeb1a3e3dc5c94aaaee49cd6c2d6b863c68a090853db440037dd395d415', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__frontoorbital_labels.npz', 'bytes': 72431, 'sha256': 'ec2feb37bd6e99808fe7dc11f875a8e780a368721b6f36af6e27ee17c9674765', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__024__frontoorbital_labels.npz', 'bytes': 69004, 'sha256': 'ae23a806d6d54ae4415468638143cec24f73f7e1ebe0fbefae724a27fcf03554', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__025__frontoorbital_labels.npz', 'bytes': 72252, 'sha256': 'e5d15d0ff8021653cbba12484fc7a0527c91b414b045b5d78a5b3ae9c12bfc1f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__frontoorbital_labels.npz', 'bytes': 72641, 'sha256': '21581844e0ef5cade28e4da603903d3a8547f1df08761d9ad8c7ba786d32ff58', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__parietotemporal_labels.npz', 'bytes': 73707, 'sha256': '250584cd6218edc5b418f7031b14194367ac215fcd416dd7679f9e6d91e58ef2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__parietotemporal_labels.npz', 'bytes': 74509, 'sha256': 'c0b9553533fa8d8dcc77671bbad4d07a03e70049e8f34476463fed3087a6f7f8', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
