import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__019__parietotemporal.npz', 'bytes': 504889, 'sha256': '9174c87b70a5728aee398747913f9bea495cade87ba9d9af9a40b2d64768ae5e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__019__random_2.npz', 'bytes': 506069, 'sha256': '4b6e704a3fae003d5f52e668110431c25c49c8e843b1d2b2c71e6899f0dcfc2e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__021__bilateral.npz', 'bytes': 504637, 'sha256': 'c79d4094748511feb0e00db181b5d64a4bfd536077a9953228c5ae9c18c9c5eb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__021__frontoorbital.npz', 'bytes': 503318, 'sha256': '7d2c5d84c09b70fdb92415a5c4c271ddc1a9df0355b15823d0028c90dfd5073f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__021__parietotemporal.npz', 'bytes': 504246, 'sha256': 'c09e2bb1f3817005ac6e9a0f8be0bcc796e7aa4873015f6824b220cd79505c0b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__021__random_2.npz', 'bytes': 504226, 'sha256': '0d8f7e1568f6ca81f2b5a09c687ca8542aac751024bfcdf0faf2b5d0234fc578', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__023__bilateral.npz', 'bytes': 505098, 'sha256': '2dfa81fb7a7e57fbf9c35cdfc5262b744b2c014ecc0b0d43d6206abdc92bda68', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__023__frontoorbital.npz', 'bytes': 500827, 'sha256': '0b3927ab21fcee8d0408afc6f87fe7d8b5f5ec152ba715d3f1f7959a2a40ec25', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
