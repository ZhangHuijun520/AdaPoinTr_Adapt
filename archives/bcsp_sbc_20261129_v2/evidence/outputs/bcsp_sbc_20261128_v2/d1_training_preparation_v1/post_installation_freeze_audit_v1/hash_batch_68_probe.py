import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__076__parietotemporal.npz', 'bytes': 503130, 'sha256': '951ce513b0c06e588c4abf661d4652098bdd62c2a0541f9403e044b952f179a9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__076__random_1.npz', 'bytes': 503043, 'sha256': '7faaa04a1f21923d5079fc4d1fb90e83d61b87340991037957e5e48dddc81863', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__076__random_2.npz', 'bytes': 505773, 'sha256': '5bcad1f1f32c648e97bafb7c0a41df3d17710c144f346b6b95749b597891d395', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__078__bilateral.npz', 'bytes': 504921, 'sha256': '90030de5311b0032c8eaa37cb7a4014c672f3e7f32124b066f140b2263c46971', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__078__frontoorbital.npz', 'bytes': 500936, 'sha256': 'b5bdfb3b4e5e1561c15b3dabd77f2baa3232d1bdd41febc9a1be99cbcb32decb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__078__parietotemporal.npz', 'bytes': 503131, 'sha256': '08b84957f7a9321a38a27df02c4f8f1d2abd6affed4769482f8fd2516ac9e9e7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__078__random_1.npz', 'bytes': 503875, 'sha256': 'c12b140f6b4a7b87ea9e251da4741b73db08f1d5107b3382c6d564c60410408f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__078__random_2.npz', 'bytes': 504310, 'sha256': '69f58130d56ef124b10636caf5e816d75bfbd02314cda95a281b260080d0ba7e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
