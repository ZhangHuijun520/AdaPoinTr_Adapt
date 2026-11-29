import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__035__parietotemporal.npz', 'bytes': 504687, 'sha256': '28012a618489ae19856a501a4551e2fa47c4c81f77904f0a05f1f693a373eed2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__035__random_1.npz', 'bytes': 502279, 'sha256': '3273f82c95bde96679c0be4a54e797cafdf7d8a88a2676e9d0862792003d6020', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__035__random_2.npz', 'bytes': 504171, 'sha256': '2f656c0919fa3046b92365a54b851b0ab3a16eed4a48fdcdd855883030e38a33', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__036__bilateral.npz', 'bytes': 505197, 'sha256': '4e4f7737d35f159909aa765a9abaffe03326275c42361c3f9b6d87f7942428fe', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__036__frontoorbital.npz', 'bytes': 502650, 'sha256': 'e1d972cd0d395ddbbf322c55bd69d46470bcceabd1c7467406f00f3eca81852a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__036__parietotemporal.npz', 'bytes': 504630, 'sha256': 'b4124ea24a6be591349dcee7bce7ff8d815577436a6ea91a92bb49c45e97e0b8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__036__random_1.npz', 'bytes': 504101, 'sha256': 'cd3d2a68dc563b5e1d407dc055dfcf0744431855bcfd84c7e89edba5c483fc99', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__036__random_2.npz', 'bytes': 504664, 'sha256': '5970041d495e2e8a36baafa7504f4a4a7e1242ff3c9afdf79176852d01d96ea3', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
