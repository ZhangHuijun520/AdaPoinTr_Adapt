import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__023__parietotemporal.npz', 'bytes': 501629, 'sha256': '21354e76341701fa73340dce5524562b59c6dde2f9f10e32c3208027525a3a58', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__023__random_1.npz', 'bytes': 502891, 'sha256': '01123a8600b841221de135ce19d1bc13223df47257fde687da4a26b80667435e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__024__bilateral.npz', 'bytes': 502885, 'sha256': '8c58574172a1e105a21f3a169764d22355df628eaf377d294970b415d0b446f5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__024__frontoorbital.npz', 'bytes': 501779, 'sha256': '299f03ddde854fc9c176dde6d806a2884abf51fdf427476583bc184846bed8e4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__024__parietotemporal.npz', 'bytes': 502908, 'sha256': '38c6dd5b613bd7b46ca07845359ba8f094bf4f8d34b3f33a3c9a63655c04d86e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__024__random_1.npz', 'bytes': 505306, 'sha256': '5e83bc3a72c6471226288142d150e0e7b6c2f764414c9620e02c86e1ee87c46a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__025__bilateral.npz', 'bytes': 504582, 'sha256': 'c2a269b2a019a746e63b478fe18d824e6542cb9e12f384ec1d62c0a427faab3a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__025__frontoorbital.npz', 'bytes': 500712, 'sha256': '6de94bca0c0ce1f0d082b6bd5db4f4900f0b1fe97af24e0efb16b8bc8e089d70', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
