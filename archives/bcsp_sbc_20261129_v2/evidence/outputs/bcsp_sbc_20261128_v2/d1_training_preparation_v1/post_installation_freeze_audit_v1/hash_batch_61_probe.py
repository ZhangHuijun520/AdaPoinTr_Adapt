import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__057__frontoorbital.npz', 'bytes': 501859, 'sha256': 'aa204fd02e1cebe442d245f75d305d755bcd923b806c40d6101e8aa58401bbb9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__057__parietotemporal.npz', 'bytes': 502450, 'sha256': 'd2df75bc9e69b2559754afc65de70c17fc3aaf791feb31aeca8fd6e993f263ca', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__057__random_1.npz', 'bytes': 505515, 'sha256': 'b04fec5e26d32fd0ed5cf838ff87b645cfd591b539c1702c3f1b026c1ce1e15c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__057__random_2.npz', 'bytes': 504097, 'sha256': '15630056fe7870d97ea5b2144a14759ca1b7c7c1ffb164b5215570684c7222cf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__058__bilateral.npz', 'bytes': 504637, 'sha256': '13350e8c01b8fc701af968b29c2b47c7843a9394b2e07ff25a23c7f9f26acd5d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__058__frontoorbital.npz', 'bytes': 502620, 'sha256': '2b03970dac149f87fdb044f42600a7ae8b4ffbb93cd8bf53bbf6ec50724cb0b5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__058__parietotemporal.npz', 'bytes': 503100, 'sha256': 'c5a614068ca7871d3e0a05a6b8d6ac8f0af924b83063415e6685924c36e61a5d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__058__random_1.npz', 'bytes': 503337, 'sha256': '3d9459b4f91df96cfb82be86edb12db7a79ddce07c8c127070b13553706dd80d', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
