import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__047__random_2_8192.npz', 'bytes': 156997, 'sha256': '7fe33dea711344cb862e2bbf7a8c14459742806c3257c289be23754f70836818', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__049__bilateral_8192.npz', 'bytes': 158094, 'sha256': 'fd7ad77bd8f47ab885226d6b1ed5f93616ac3cfe3e6ab81cb6cbef6fbdb5ffea', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__049__frontoorbital_8192.npz', 'bytes': 157182, 'sha256': 'cb8d4790f7634c2bdcfa524314392a787238b765f8915dc4efcfe60bf67ec074', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__049__parietotemporal_8192.npz', 'bytes': 157673, 'sha256': '4bdeb81d424270bb74c6cc583684c85e997d6210acfd155a0084d6783038dc4a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__049__random_1_8192.npz', 'bytes': 158740, 'sha256': '69754715149dd880d8d81fa4d60a71f69d84624499628f8731ec4f59966efb43', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__049__random_2_8192.npz', 'bytes': 157664, 'sha256': '504d8ab1ec63084cc79d05f6cc3254ff94d4f8ff4d3236ec4e43ea3cef85576c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__bilateral_8192.npz', 'bytes': 157909, 'sha256': '24e12b37066d727e64d6b925197852a8bd0f1af783aa7eebb31f85b1906ba381', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__051__frontoorbital_8192.npz', 'bytes': 156448, 'sha256': 'd8244b5b722fae6e29bb5d2c4f4b122032ce1e8aad11690e1689b26a23118949', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
