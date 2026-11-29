import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__071__random_1.npz', 'bytes': 504392, 'sha256': '39b4430122e969c9cd4b3c575945224792b3c7a73e280c90ebd59b3725ecddef', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__071__random_2.npz', 'bytes': 504305, 'sha256': '9ba0600878e91545980190d5e1af3e6246db9b15ff06b30af94e8346bd5c578a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__072__bilateral.npz', 'bytes': 504521, 'sha256': '3c3810972fe65b2f762505758ac01a9b884e8340c6347fc5e4515a4a1f558ed6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__072__frontoorbital.npz', 'bytes': 502782, 'sha256': '84c77cc4328962543d4fa5bbf42c081296a33512d8a45737e1480ca9688ed7a4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__072__parietotemporal.npz', 'bytes': 503465, 'sha256': '781bffca35ecca8a369f38edd42bf9cee4a18d288bfa4a75643ea5b5372e5d50', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__072__random_1.npz', 'bytes': 500686, 'sha256': 'b6c48b0e5b93bc520ce8a2734f7a5a41381c41ef24e11a6971ff9518c323a9eb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__072__random_2.npz', 'bytes': 504823, 'sha256': '662c96a2193240d6daae9a8333404bc8daaa4130cc7af65dd31d5c9ec0ab87b1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__073__bilateral.npz', 'bytes': 504877, 'sha256': 'e991e4f490a13a643a39ac1c3b3ab1b820e5f467c44bb227ba5193af50c6943b', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
