import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__013__bilateral.npz', 'bytes': 503644, 'sha256': '285d956590c46e7d47580cb41f0010b3b1dd31d2f2324bfc537512f4aab9d80d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__017__frontoorbital.npz', 'bytes': 501654, 'sha256': '03357685ffeb9f2fa995c380a92d238fb6842fba3b183281887a0b4abdeaca2d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__018__frontoorbital.npz', 'bytes': 501836, 'sha256': '58550d03786c11c241576e5c1401632ed5dc5facc464d39c40ff135a01343977', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__019__frontoorbital.npz', 'bytes': 500732, 'sha256': '0c6b7d3710286ec451fd05ab183b176466613199754deebd077d46b08da76001', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__021__frontoorbital.npz', 'bytes': 503318, 'sha256': '7d2c5d84c09b70fdb92415a5c4c271ddc1a9df0355b15823d0028c90dfd5073f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__023__frontoorbital.npz', 'bytes': 500827, 'sha256': '0b3927ab21fcee8d0408afc6f87fe7d8b5f5ec152ba715d3f1f7959a2a40ec25', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__024__frontoorbital.npz', 'bytes': 501779, 'sha256': '299f03ddde854fc9c176dde6d806a2884abf51fdf427476583bc184846bed8e4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__025__frontoorbital.npz', 'bytes': 500712, 'sha256': '6de94bca0c0ce1f0d082b6bd5db4f4900f0b1fe97af24e0efb16b8bc8e089d70', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
