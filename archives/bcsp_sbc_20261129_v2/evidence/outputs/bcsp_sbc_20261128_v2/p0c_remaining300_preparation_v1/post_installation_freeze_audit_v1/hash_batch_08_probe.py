import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__parietotemporal_labels.npz', 'bytes': 75343, 'sha256': 'b0d4f25531ea6e12d9eb4cc7747047b44a043236657fa0e5d6296db56f8ac3e3', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__random_2_labels.npz', 'bytes': 74863, 'sha256': 'ce12b815583d6b6dab754f36b906c89ff0beca5f708b63eeeabe45ada79e8a50', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__bilateral_labels.npz', 'bytes': 76569, 'sha256': '2cb282d2e9beda02b28e199f3081a3327b74cd36c599db3f62c4b7a9623c2332', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__frontoorbital_labels.npz', 'bytes': 71896, 'sha256': '1e01fce36ef4bd631cf53b8f3bc2906445777c1159018ba1042953ea36b90d35', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__019__parietotemporal_labels.npz', 'bytes': 74433, 'sha256': '6aeded62319b366a62b066d67c7b7aeae8aa54937bd48c596dc855b4db988bd8', 'kind': 'installed'}];out=[]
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
