import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__034__parietotemporal_labels.npz', 'bytes': 75155, 'sha256': '4c3011ec06dbd962cb10a046344ba8f8b8b3ad246a02a2570a013001b30dd78e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__035__parietotemporal_labels.npz', 'bytes': 77920, 'sha256': '9cd24d8f80fd72a4a0829ab1dfc730610b33a5c3dfad5a3c4851ccf5a6a85bb2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__036__parietotemporal_labels.npz', 'bytes': 76136, 'sha256': '3536bd8230a422562db275ba5851de178d887046a201692431cd73c93e998540', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__parietotemporal_labels.npz', 'bytes': 72069, 'sha256': '6be9b9e9cd490aac6b71eadef292a43f7f17f76f36f9fbac3a463afc65c5ffa4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__parietotemporal_labels.npz', 'bytes': 75786, 'sha256': 'ff6f6c0689d44b91210455760cdc6aa87eaa309fe62ee02c500cd5ef26077abf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__041__parietotemporal_labels.npz', 'bytes': 75927, 'sha256': '7df7868bb20acf789bad20a1d5476ef1419a1f2fc27207c77e12372534b536a1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__random_1_labels.npz', 'bytes': 78500, 'sha256': 'ea8da99a134e5ed68a52f440407822ec4e637c66dcbfc745845f43d09b4591b2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__random_1_labels.npz', 'bytes': 75667, 'sha256': '917112fccb79ce54af2b8afbb21a80d9612d24420e0b43a9f5c62c12b86eab0d', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
