import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__031__random_2.npz', 'bytes': 503731, 'sha256': 'cf470d3bf7a6b08d20f4c6fadd722f31a72d190ec752e167213a3d8fbec5deae', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__034__bilateral.npz', 'bytes': 505397, 'sha256': '68032724f718ed8e91cede3622c09ca42bc7545f3d51a8da98e28e39761c7c68', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__034__frontoorbital.npz', 'bytes': 502907, 'sha256': 'e432f3aa67097782b49f2d48d0ab2e88c9ee0532a2c41b3e7a94ede1e9e00a1e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__034__parietotemporal.npz', 'bytes': 502186, 'sha256': '536183ae9cd7463d2407991fd7b54078d0ef4419f97978f396ec0417733f1c70', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__034__random_1.npz', 'bytes': 503198, 'sha256': '26bd0d87a28ab203493993a45a125fc4359895a54e913110794849b0a6cb265e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__034__random_2.npz', 'bytes': 503447, 'sha256': 'f7e16dae63d425335a978b8d3c1a2f7f6301473a5056919d90a2a4c7d9d6d615', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__035__bilateral.npz', 'bytes': 504122, 'sha256': '444d1572d8111cbe508dd70bf7c0bf9c266793bf10544dab4149abc21d33e1d0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__035__frontoorbital.npz', 'bytes': 502223, 'sha256': '763ee990398b23bfae197bc61c7922decd932fa0e7dc7a1cbe6d1add278817c8', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
