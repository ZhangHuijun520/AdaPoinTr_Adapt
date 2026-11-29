import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__045__random_2.npz', 'bytes': 504563, 'sha256': 'fb59dd1b7f813e0ac4392102cebcacde810e100909427cbfc993e8a423514967', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__047__bilateral.npz', 'bytes': 503308, 'sha256': '0b4f989c971d1c4388b253f25c8290dc5aac4e17352e823642b29e9301880aea', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__047__frontoorbital.npz', 'bytes': 500706, 'sha256': '8a3a5c117a79de26f161836c6675afe4766949fe539f8c399e2f3c435e9bd2ee', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__047__parietotemporal.npz', 'bytes': 500088, 'sha256': '91bdbda54ede1359187e5ce6897baef70ba577aa29d87419862bbd8af63ee4f4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__047__random_1.npz', 'bytes': 504707, 'sha256': 'c3fbf3a8821cbd415c227f3c661df88fe471e3114dde68dac5cd03496fd974cf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__047__random_2.npz', 'bytes': 503215, 'sha256': '4d5269eb2a2ec92a50030de9b84b1dc95eeb0ca97af5f4502f2780f3409ddb0f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__049__bilateral.npz', 'bytes': 504576, 'sha256': '42f759ee43443102825b01329576aa6301ec08c85a3772fbe308e654139fbf4f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__049__frontoorbital.npz', 'bytes': 502452, 'sha256': '1e4cd3f9f083c6292250ff68b7f86421acc6bc3ca4a2d206bf35c802f2b1f564', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
