import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__076__parietotemporal_labels.npz', 'bytes': 76532, 'sha256': '93271db688c5553aca1849feed2a3423f3d4593af2eacffa6eb49eca23c4d0eb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__076__random_1_labels.npz', 'bytes': 75225, 'sha256': 'b6f59802a1244afa01dc5feca417a635c86432fea281e08754ae350efa342d53', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__076__random_2_labels.npz', 'bytes': 78623, 'sha256': 'ee247c693fa25e07073e7175b989617d0827fe71a08ca62849ab86f859a44779', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__078__bilateral_labels.npz', 'bytes': 77376, 'sha256': '18f5ca36195c31fa571db22ffa127a988c873d1033fad980d17adaecc7e6ad72', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__078__frontoorbital_labels.npz', 'bytes': 70469, 'sha256': '51fe84561c7560bb3265373c310cf69a133751d0b17a4c6b19151a90b8977243', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__078__parietotemporal_labels.npz', 'bytes': 74579, 'sha256': '8567ee22a9b51ed40b01926eb578338200e6a0ca32171a9738af2d149f7e60c4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__078__random_1_labels.npz', 'bytes': 78809, 'sha256': 'f1045c4bb38012c091eb4b7d53dceba95b967d4cb5d25cb8145b434e3e2acc88', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__078__random_2_labels.npz', 'bytes': 76098, 'sha256': '6b323e8e65b1ae1b24d0e5d36d424c06aec1ac1e5b809f7784f819c9230d0968', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
