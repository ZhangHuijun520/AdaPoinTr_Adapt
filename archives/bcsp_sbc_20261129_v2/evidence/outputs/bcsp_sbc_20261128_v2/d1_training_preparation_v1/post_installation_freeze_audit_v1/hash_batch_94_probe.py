import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__025__parietotemporal_labels.npz', 'bytes': 71192, 'sha256': '25cbf27ebe11728926a326ad9600315a91d9478be7c51dff678ca5140cf0e38a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__025__random_1_labels.npz', 'bytes': 74657, 'sha256': 'da6c93322a4a62158e51491999dc5f9fd87a681f074b65513124df129aa6f62e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__bilateral_labels.npz', 'bytes': 75854, 'sha256': 'fd98d3ec6be6e3886ce22ee9c86ae2c04ae413a1a8bd8086fe5d868d8ed812f1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__frontoorbital_labels.npz', 'bytes': 72641, 'sha256': '21581844e0ef5cade28e4da603903d3a8547f1df08761d9ad8c7ba786d32ff58', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__parietotemporal_labels.npz', 'bytes': 75587, 'sha256': '68aa1f7d0ce237e5e734dd1fa7a913d49eb64c66d51f90875aecdd896c725e08', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__random_1_labels.npz', 'bytes': 79177, 'sha256': '7e02074eb2a3615abbeaf4bc2a0e9ac06cd61b3109f43cefe901b610bf958d62', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__026__random_2_labels.npz', 'bytes': 74737, 'sha256': '95330aff855e942a0d16a128269d4ff1e92c25d0ea6f99984f19d665414faf7d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__bilateral_labels.npz', 'bytes': 76412, 'sha256': 'bd68315b4af012ff8cdcefd76f6e2924c2a6104ca875fc4cb3f31c0dfe4b84ac', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
