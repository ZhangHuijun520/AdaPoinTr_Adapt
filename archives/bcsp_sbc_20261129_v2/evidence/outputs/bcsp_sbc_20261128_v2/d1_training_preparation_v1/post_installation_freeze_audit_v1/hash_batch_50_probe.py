import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__025__parietotemporal.npz', 'bytes': 504990, 'sha256': '5b6fdcd39fe99a41957462315f339eaa065ebb8e12d7ad4dc85f3cf3cbece40f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__025__random_1.npz', 'bytes': 503478, 'sha256': '344cb7623e8825ee41b540b07741b115c233200a3c0e7165bb89f454e73d7dca', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__026__bilateral.npz', 'bytes': 503084, 'sha256': '28b054b3c937b254e09defd3c07b80677708f2332d277ca5e34121296d5cb6a3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__026__frontoorbital.npz', 'bytes': 502589, 'sha256': 'a2fb20b2c23c974463e38e78ef28e218e3c9837821b8e470f4ed2652658e816d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__026__parietotemporal.npz', 'bytes': 501892, 'sha256': '5d403a3ddc28e9d76a21424d3998324b3ef168db82af12e1885664a6f8fb7f4f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__026__random_1.npz', 'bytes': 505781, 'sha256': '26862c78fdac22948f8e70953df87d1cdae0a0416a9ab39e5d0c64d3dfbfb38b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__026__random_2.npz', 'bytes': 501527, 'sha256': 'e3b48b557c49320c14aa2c753a41a27265d2d62689239097dd21f4e80dfc9ffd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__028__bilateral.npz', 'bytes': 504596, 'sha256': '969b4bb678cda96d531713a976536da95a19e2268b43c11988482f81d0486337', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
