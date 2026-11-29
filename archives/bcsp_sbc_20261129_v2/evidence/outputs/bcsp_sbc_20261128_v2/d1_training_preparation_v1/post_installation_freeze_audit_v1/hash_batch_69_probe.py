import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__080__bilateral.npz', 'bytes': 504587, 'sha256': '6b19656c1b455dd8fe0d94482d30af3af2af3d942cc596edbbe96d7841f97508', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__080__frontoorbital.npz', 'bytes': 502303, 'sha256': '6bf5a2afcaef1d6d0699d46d80d64a99b4714985ca9addc1bb70a7565775e0cc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__080__parietotemporal.npz', 'bytes': 504501, 'sha256': '2c61d1839f6bd07e8ef3dabd2d63dc80810ee87050f9ea20fbb546148ccf2ec1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__080__random_1.npz', 'bytes': 504968, 'sha256': '39365b41a3361b8a46412c909c8bc7385493dc54878fd4bb1ecee86e06c6ea9d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__080__random_2.npz', 'bytes': 503997, 'sha256': '49f281acd203ac529cdc7124b5d7c887eab49ca96c3364faa4090b60d8e8ee74', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__081__bilateral.npz', 'bytes': 503747, 'sha256': '209fd0ad5f9deafed6a55c31597c32fecb721f2c95a01855c6f6cf15e870b926', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__081__frontoorbital.npz', 'bytes': 500914, 'sha256': '5c272e87adbd511bc169ef6b2fd745ee8b06a19e8b07d7802118bf7d6599aab8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__081__parietotemporal.npz', 'bytes': 502651, 'sha256': 'c412cebf026cb87886e4be3a06867031c4682da3686a3ecf93d2a871223429b6', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
