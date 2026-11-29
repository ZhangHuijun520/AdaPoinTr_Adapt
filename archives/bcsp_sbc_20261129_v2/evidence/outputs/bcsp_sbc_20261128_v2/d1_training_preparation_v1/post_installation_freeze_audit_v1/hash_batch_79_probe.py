import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__112__bilateral.npz', 'bytes': 506029, 'sha256': 'b4db18b21e105eaac15abb6b9894f0c5b531a06c996a449fe5eb0a9c88f3aefb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__112__frontoorbital.npz', 'bytes': 503175, 'sha256': 'f9f025f031847e64c1aed84a0ce0bb8ae70c4948c2f6c03d7cd4e468678a745a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__112__parietotemporal.npz', 'bytes': 503085, 'sha256': 'd4081bbe34ac6106f038b23e6308faec4a737e5c640d785bc1245d9e3d9933af', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__112__random_1.npz', 'bytes': 505437, 'sha256': '5e966f16f5280bedee27467d1460c92b8c93e1ab60f7cb37336e660f0b18117a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__112__random_2.npz', 'bytes': 503466, 'sha256': 'ea98e58a008bcee3fe023b947f0d7e160c88d9554982c5c2a44218d52605714f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__113__bilateral.npz', 'bytes': 505506, 'sha256': '0ff5c94b48155d5afc0effb045e5a54a05f5022355df085f9d21af32521414bc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__113__frontoorbital.npz', 'bytes': 502243, 'sha256': 'ecec25c37d64a6762b730d8ee9526c3eef56e0bc0ebeb8e5d427362717d57e5c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__113__parietotemporal.npz', 'bytes': 503755, 'sha256': '869b09ec84e96c40ba66bae7278bdb62ab91f6cd38a7fc319cd153f0370f83b1', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
