import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__017__random_1_labels.npz', 'bytes': 76444, 'sha256': '93b38f6b0f91fb2e568318e72707be4d9d5e85804e2d468e5c6a5892a54fc5e9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__017__random_2_labels.npz', 'bytes': 75714, 'sha256': 'd517384bd8a1bf6abc08f8fc94dc6dd8eaa4ac75ff780da13ac8be936acc59f0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__bilateral_labels.npz', 'bytes': 75742, 'sha256': '90150c34a59f842393fc66d66fa40c633ad87678df928554d52a8914affd7e83', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__frontoorbital_labels.npz', 'bytes': 72528, 'sha256': '403b8133114de7be097378ff49c1399968f8ac136acb06926306c5caedc915bb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__parietotemporal_labels.npz', 'bytes': 75343, 'sha256': 'b0d4f25531ea6e12d9eb4cc7747047b44a043236657fa0e5d6296db56f8ac3e3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__random_2_labels.npz', 'bytes': 74863, 'sha256': 'ce12b815583d6b6dab754f36b906c89ff0beca5f708b63eeeabe45ada79e8a50', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__bilateral_labels.npz', 'bytes': 76569, 'sha256': '2cb282d2e9beda02b28e199f3081a3327b74cd36c599db3f62c4b7a9623c2332', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__frontoorbital_labels.npz', 'bytes': 71896, 'sha256': '1e01fce36ef4bd631cf53b8f3bc2906445777c1159018ba1042953ea36b90d35', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
