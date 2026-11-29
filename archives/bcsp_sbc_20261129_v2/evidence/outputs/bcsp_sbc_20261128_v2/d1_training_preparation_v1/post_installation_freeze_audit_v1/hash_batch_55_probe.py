import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__039__random_1.npz', 'bytes': 505324, 'sha256': '973a3baf338dfe7e076b72ff3341e88e37e10e03e5f458161f73c110c92b4515', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__039__random_2.npz', 'bytes': 504468, 'sha256': '8a3a32f225cfb183e4ca57f7b74a84f03fc2434fa33bdad5df988972da69bfbe', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__041__bilateral.npz', 'bytes': 504885, 'sha256': '299744d26f0289a904ae60e665cfc4795126ffabf3888b46036cdcd8dcc5e6fd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__041__frontoorbital.npz', 'bytes': 502295, 'sha256': '7ebaf711b2abcb7779fa248f3871012d3e704bc36eaec1bb816cb437cb0987ab', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__041__parietotemporal.npz', 'bytes': 503421, 'sha256': 'e0f6a8acf26e160f6f8b9a1bd65c3ca01c6a4bb2cf2b62bdaea654b895ce8298', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__041__random_1.npz', 'bytes': 503190, 'sha256': '4c2a1eb18d6b4b7907aba5ee03b79c278110958fb42e2adb1fab2c397174fd3e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__041__random_2.npz', 'bytes': 505357, 'sha256': '06b8a41b96ca6a4d8aee5fde249e5ffea39cf24bb2dc00f474cfdaee8df5084c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__042__bilateral.npz', 'bytes': 505233, 'sha256': '689fcb9871e83c6c95b00fe2f625612c6cd0029a3e9470dc5e1fae7845475172', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
