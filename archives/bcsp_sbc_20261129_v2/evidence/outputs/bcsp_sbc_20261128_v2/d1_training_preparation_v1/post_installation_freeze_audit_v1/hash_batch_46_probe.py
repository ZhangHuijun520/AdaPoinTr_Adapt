import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__012__random_1.npz', 'bytes': 505003, 'sha256': 'acc914acc6f93be10d300c3f9eacd75d4a7f115f694562c4094e9e939df4c284', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__012__random_2.npz', 'bytes': 501643, 'sha256': '743dda2cd61ffbacc1a22acf431c7f9e7e9f4eaf64f5db85b8a0c6a46218344d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__013__bilateral.npz', 'bytes': 503644, 'sha256': '285d956590c46e7d47580cb41f0010b3b1dd31d2f2324bfc537512f4aab9d80d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__013__frontoorbital.npz', 'bytes': 501513, 'sha256': '9ae4e0cf3dab1dd55b78bc25700dce2144f8d817d0164da3457f65ab0a1ec202', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__013__random_1.npz', 'bytes': 505311, 'sha256': '661b098e35e1825adedfd92725df00922b3eb79a46ae7118dbd4427ea1b8f223', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__013__random_2.npz', 'bytes': 504190, 'sha256': 'e4672f16e5ac646cecdab7bf602151ce81702b186d9fd0d176bf3759f20d5bb9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__017__bilateral.npz', 'bytes': 504647, 'sha256': '8defe2f10b339eb2691273be35abdff53328567f43911ea29066a1be95c4ae88', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__017__frontoorbital.npz', 'bytes': 501654, 'sha256': '03357685ffeb9f2fa995c380a92d238fb6842fba3b183281887a0b4abdeaca2d', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
