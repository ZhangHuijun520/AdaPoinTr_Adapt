import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__110__parietotemporal.npz', 'bytes': 504691, 'sha256': 'b532e3086173fa1794f98291230e6637cd07610188557f969992fa6da4e2b3a2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__110__random_1.npz', 'bytes': 503626, 'sha256': 'a1b738eecfda69b5defe411a2259208196865ba8ff1ee59effb8710387efdd3e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__110__random_2.npz', 'bytes': 504802, 'sha256': '9a8093a973cefe3fd292a35159f9fcc8fc5450c4ef8872495048bd14477f6184', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__111__bilateral.npz', 'bytes': 504308, 'sha256': 'b5ad7e269f6a8f024e89a2e10bdebb39acad4e82c60f0d955cf99f3c50916bec', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__111__frontoorbital.npz', 'bytes': 502654, 'sha256': 'd8d14e6644fefb6ffe6a05d4baa5ca06a2c660ddf9d41953d24882ed5b14fe55', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__111__parietotemporal.npz', 'bytes': 503267, 'sha256': '3164364a86e2120a006b15d3b6e307bb43d6007db5c4c564f737797114653b59', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__111__random_1.npz', 'bytes': 501661, 'sha256': 'a7352729b3d74052c36bb6ede366762ce60865816e68b462aa9e4b0b4e430afd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__111__random_2.npz', 'bytes': 504646, 'sha256': 'e2779197d4d64664edc9c586e81794cb5ad0d916adc74792914010c31ccbcd9a', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
