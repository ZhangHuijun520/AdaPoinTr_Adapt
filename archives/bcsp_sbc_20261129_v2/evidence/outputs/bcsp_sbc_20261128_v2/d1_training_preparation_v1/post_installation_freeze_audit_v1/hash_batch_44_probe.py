import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__002__random_1.npz', 'bytes': 504660, 'sha256': 'e0d106f439e262568145c14131dbdaeef97577da5ed736c3bec1c2a240fe62d4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__002__random_2.npz', 'bytes': 504596, 'sha256': '35f8f0dd7c0bd78292c726e30e3daec085d5138cfdabe98af553df88d8ac5109', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__003__bilateral.npz', 'bytes': 504905, 'sha256': 'c10a9144f5e3bc27ba8d6b465803426da5a2de730ce6e1d6a2ee25f472a99fff', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__003__parietotemporal.npz', 'bytes': 504963, 'sha256': '8ec02b5f4c237ffc9058bb7bc476b74d4555c85604070c8cdb67c2823d35c484', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__003__random_1.npz', 'bytes': 503500, 'sha256': 'f04bdec62410367d48f20ae6075decb1d7ee7dba9b0b15b8eaf42fb788992c90', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__003__random_2.npz', 'bytes': 505102, 'sha256': '4ba2801fa4f684a58820d47b5f4b0af0ccc670ba8ba34c0f799d7a9cc4930b8e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__006__bilateral.npz', 'bytes': 504421, 'sha256': 'cbb49e42e809f91b55dd175acd62af78def733fc8daac6ebe577afefd8391603', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__006__parietotemporal.npz', 'bytes': 503783, 'sha256': 'e2d135ff0898032fab86c390dae94d419526fd3c5c596935233ec96d5a45f1ff', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
