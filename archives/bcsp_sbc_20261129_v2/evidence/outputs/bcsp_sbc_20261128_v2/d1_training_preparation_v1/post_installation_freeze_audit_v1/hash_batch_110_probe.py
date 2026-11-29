import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__frontoorbital_labels.npz', 'bytes': 72414, 'sha256': '6120ed4b656650bf5992791403fb9402da4b70053de38fd960d2780fea38ae98', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__parietotemporal_labels.npz', 'bytes': 75371, 'sha256': '0f90b606f008bd4a5eae527ae25d9a00f909186b0be1990bf3c144eea479cd9d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__random_1_labels.npz', 'bytes': 77643, 'sha256': 'e0ac2fe8d58e41086f92c564b519eca0fd9564bdab9900860d7c741aa8562aae', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__073__random_2_labels.npz', 'bytes': 78184, 'sha256': '59c60b26206b8b833cf995d0c060e64126e8fab4c6f9b3f2a682c7f1f9f2657c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__bilateral_labels.npz', 'bytes': 74972, 'sha256': 'a0889bc03a7b10ee727f33746b20c1af96fb8818a4c843748f34fb8adadb241a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__frontoorbital_labels.npz', 'bytes': 71795, 'sha256': '4740c9bf1f1eebb3de7dc04c5d85c54ada27e1416190a7c43f6467c9457dd48c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__parietotemporal_labels.npz', 'bytes': 76417, 'sha256': '6376895d6ab250fc74b83965916b04ab4096e44ec3db3fd451c0e81da6d01a66', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__074__random_1_labels.npz', 'bytes': 78458, 'sha256': 'f40bd09702ebe03eca4a75d1d59994f0df639a0e255cb895c5bac51b931662e7', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
