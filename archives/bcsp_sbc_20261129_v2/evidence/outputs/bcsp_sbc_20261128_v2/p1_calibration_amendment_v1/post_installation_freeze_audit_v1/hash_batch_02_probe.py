import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__000__bilateral.npz', 'bytes': 504864, 'sha256': '06a96832952ddb5c2ab3f43774538f9a83e7186471e70f866f494139b67708fa', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__001__bilateral.npz', 'bytes': 502863, 'sha256': '287c70d07817ef33b77e9f5b834f94cefdada2bab9e84e6a8888607c798c2e6b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__017__frontoorbital.npz', 'bytes': 501654, 'sha256': '03357685ffeb9f2fa995c380a92d238fb6842fba3b183281887a0b4abdeaca2d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__018__frontoorbital.npz', 'bytes': 501836, 'sha256': '58550d03786c11c241576e5c1401632ed5dc5facc464d39c40ff135a01343977', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__028__parietotemporal.npz', 'bytes': 501239, 'sha256': 'c00e0597ad9e7eaf150a6b999b8845456c2e617abd9f9bc88534c5c6bfdeb0d8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__031__parietotemporal.npz', 'bytes': 499472, 'sha256': 'da536f645a3e59755379d95ea89bf0d8517181ba07b3dd50ae567eb182149055', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__042__random_1.npz', 'bytes': 504885, 'sha256': '5d7f4aba59a2e37d5795cebf97b27abb4128280ae3d50568418dae09da6b9397', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__057__random_2.npz', 'bytes': 504097, 'sha256': '15630056fe7870d97ea5b2144a14759ca1b7c7c1ffb164b5215570684c7222cf', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
