import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__056__random_1.npz', 'bytes': 505258, 'sha256': 'ff2c6c8dff21628235ca1bc5ff1cb254f1b3c24add28ffba53f32210eb7143b2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__057__random_2.npz', 'bytes': 504097, 'sha256': '15630056fe7870d97ea5b2144a14759ca1b7c7c1ffb164b5215570684c7222cf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__058__random_2.npz', 'bytes': 504610, 'sha256': 'f6f38e6e6f835f76033bb0894155e070432bd1332447b8f90ec0070ec459858e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__061__random_2.npz', 'bytes': 504157, 'sha256': 'd43185f0bf15fc2daa4d16c164813e5f9d18b94495ed77058304bd150b9a7860', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__063__random_2.npz', 'bytes': 502984, 'sha256': '5412076e64a00df5d47004c55bbd3411766dac8bc700c939d1271324489172c2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__066__random_2.npz', 'bytes': 504806, 'sha256': '39dd624ca9b703d2d8bf48de5bc320c4c9d7ac5b45d611a5c73217630396e2dd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__067__random_2.npz', 'bytes': 504753, 'sha256': '807b290a138996117ee0e0a60efa78d9f39af5269426117368b65c74de705968', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__071__random_2.npz', 'bytes': 504305, 'sha256': '9ba0600878e91545980190d5e1af3e6246db9b15ff06b30af94e8346bd5c578a', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
