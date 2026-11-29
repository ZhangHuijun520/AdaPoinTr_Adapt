import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__067__bilateral.npz', 'bytes': 504704, 'sha256': '3d618188a6587cf21afafdb4c5955cada1ec222a634132e1b34a1cc497a64a1c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__067__frontoorbital.npz', 'bytes': 501623, 'sha256': '7ba14995f58ed5a53c7c7fd013e54fa3126d2e5a7334643018edf66c270706a4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__067__parietotemporal.npz', 'bytes': 505051, 'sha256': '1ddf50e6fbf9faff72da2eedbd84c5883973882540c10243914004f12f144c5a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__067__random_1.npz', 'bytes': 504293, 'sha256': '703f4d8835484ba33052f5feb3f5e030cb6f7affd92506f405929ba660546f85', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__067__random_2.npz', 'bytes': 504753, 'sha256': '807b290a138996117ee0e0a60efa78d9f39af5269426117368b65c74de705968', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__071__bilateral.npz', 'bytes': 502127, 'sha256': '2598a2ded6812c2036bd0bbb981019786a46dfcce419f497b84c9d40c363033b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__071__frontoorbital.npz', 'bytes': 500619, 'sha256': 'cae4346382cbd582b9a2c60558f77745926324eeac5684c027d99d6cabe29ec7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__071__parietotemporal.npz', 'bytes': 504988, 'sha256': '1c39f17b4b1fb08602fa5071dd6aec48214289d28806b5ab764f1da7ae773498', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
