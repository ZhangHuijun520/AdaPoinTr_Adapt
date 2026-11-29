import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__021__random_1.npz', 'bytes': 504493, 'sha256': '3b6c30c8ee6b6bebcbedde1ff8e3067afac1043b41b75a107192cfba6facce04', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__023__random_2.npz', 'bytes': 505676, 'sha256': 'c531bff35f580fc943e972efbf4753bec22e370dfaf84cf4dd8f108068113556', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__024__random_2.npz', 'bytes': 504151, 'sha256': 'e70fd3c45badcb5738ae42ce576a8cc7195b5342a31c83237a5f84eb0275745d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__025__random_2.npz', 'bytes': 504025, 'sha256': '26010337c2ffbec4b03b3d47c54a0698a338ffa08ddcb0d3b00c3fb156e95a46', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__003__bilateral.npz', 'bytes': 504905, 'sha256': 'c10a9144f5e3bc27ba8d6b465803426da5a2de730ce6e1d6a2ee25f472a99fff', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__006__bilateral.npz', 'bytes': 504421, 'sha256': 'cbb49e42e809f91b55dd175acd62af78def733fc8daac6ebe577afefd8391603', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__009__bilateral.npz', 'bytes': 503760, 'sha256': 'b8357f7671d372e137b073e8e4106c25fa2bbd2d2fac9fb717ef4b97fe0f057d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__012__bilateral.npz', 'bytes': 504589, 'sha256': '6348792a24ecfd62b53af3372079b5a2872d3deffc50180475082d892a31916f', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
