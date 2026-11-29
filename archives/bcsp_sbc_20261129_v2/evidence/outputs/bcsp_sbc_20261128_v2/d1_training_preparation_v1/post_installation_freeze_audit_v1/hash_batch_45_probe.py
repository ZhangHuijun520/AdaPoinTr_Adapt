import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__006__random_1.npz', 'bytes': 504033, 'sha256': '260a95fbe76841efb389b1afc4e5269dac394df4971583df57c4f68b3a9854f7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__006__random_2.npz', 'bytes': 505330, 'sha256': '62c4b86e6deff09508b399a60935e9c5aa947a0ffa0f4bde985be6a35c3eb571', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__009__bilateral.npz', 'bytes': 503760, 'sha256': 'b8357f7671d372e137b073e8e4106c25fa2bbd2d2fac9fb717ef4b97fe0f057d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__009__parietotemporal.npz', 'bytes': 504962, 'sha256': 'cbf4c1168d493b3aea1dcacade06a0f0f126ab745c1ce78624c7fbfe8e8ccc95', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__009__random_1.npz', 'bytes': 504735, 'sha256': '648f717df4ae3ca13ac9161aacf67000ae0e682e1d6ebfcd070c2d939b0eb486', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__009__random_2.npz', 'bytes': 505400, 'sha256': '8d02ff3e8bc1c2df491ad49f9d3364cc10e486c12d6f3323dd042adb3a626ac4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__012__bilateral.npz', 'bytes': 504589, 'sha256': '6348792a24ecfd62b53af3372079b5a2872d3deffc50180475082d892a31916f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__012__frontoorbital.npz', 'bytes': 502408, 'sha256': '39adc9235cf9a1fbd91e8304f21b7faf215fa49f7a498193daba0cb1303303ed', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
