import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__058__random_2.npz', 'bytes': 504610, 'sha256': 'f6f38e6e6f835f76033bb0894155e070432bd1332447b8f90ec0070ec459858e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__061__bilateral.npz', 'bytes': 502743, 'sha256': '018381b35d06f2a4709e3c3fc1278dbc8987b7e9b12d8519600b1a4591178055', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__061__frontoorbital.npz', 'bytes': 502664, 'sha256': '2e5d5f94031bb2b7accb0cc54cf0ce7276ab6d95adacbeea6332a99f50ce8586', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__061__parietotemporal.npz', 'bytes': 502896, 'sha256': '8ab484ff5d383e0cf164f33224ad47863643b0fd5cb5a41f03ba15143e4480e3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__061__random_1.npz', 'bytes': 504922, 'sha256': 'f092ebdd438d6c72181f294fa5e8e02b3d3c342c8a386b6b17e8f7062c9feb18', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__061__random_2.npz', 'bytes': 504157, 'sha256': 'd43185f0bf15fc2daa4d16c164813e5f9d18b94495ed77058304bd150b9a7860', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__063__bilateral.npz', 'bytes': 502666, 'sha256': 'ebe1225a2261bed7a4bbf407a362e1b4b424e130985e6db351ffad27de2037f4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__063__frontoorbital.npz', 'bytes': 501127, 'sha256': '2aeb54503ed793cad2d78c0923a4604a69f532d1927edfe3dfba3ed9023b78f7', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
