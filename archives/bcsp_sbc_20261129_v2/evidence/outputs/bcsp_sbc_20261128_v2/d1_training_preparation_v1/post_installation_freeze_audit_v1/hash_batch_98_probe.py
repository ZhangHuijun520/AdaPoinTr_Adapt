import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__bilateral_labels.npz', 'bytes': 76434, 'sha256': '4e7eb9722c2c15797c30c2a3171dc20d2bf4cbe054ee54a0ae54d65df4413ce7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__frontoorbital_labels.npz', 'bytes': 70067, 'sha256': 'cf083294f9ea52efc590f528eee81c28282ffe7b0d43f22820392420cffde671', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__parietotemporal_labels.npz', 'bytes': 72069, 'sha256': '6be9b9e9cd490aac6b71eadef292a43f7f17f76f36f9fbac3a463afc65c5ffa4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__random_1_labels.npz', 'bytes': 77277, 'sha256': '91948bef69c73a29a103002c12b5c61a45f2203b513d46708b3c7adead03bc49', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__038__random_2_labels.npz', 'bytes': 77338, 'sha256': '6227ad0ce77229a532281e5e417d4a01710add538185e4963f4f2ef4a79c1633', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__bilateral_labels.npz', 'bytes': 73339, 'sha256': 'e3051decfd1a6bb3f1daa675cc133e05c6d9aa28ef56d9bd8b79d00018f92e1f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__frontoorbital_labels.npz', 'bytes': 72649, 'sha256': '6d6498a620955a6a23df5b7cba3069e9e26466829607731e4320774a64cb267f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__039__parietotemporal_labels.npz', 'bytes': 75786, 'sha256': 'ff6f6c0689d44b91210455760cdc6aa87eaa309fe62ee02c500cd5ef26077abf', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
