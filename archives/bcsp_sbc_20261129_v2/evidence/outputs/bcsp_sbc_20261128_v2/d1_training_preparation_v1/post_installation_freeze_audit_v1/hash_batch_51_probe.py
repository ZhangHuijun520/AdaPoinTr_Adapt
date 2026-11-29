import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__028__frontoorbital.npz', 'bytes': 502047, 'sha256': 'ded9ee28d6e1922944996776d58b66735564742733040e088413e0563e0ad01e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__028__parietotemporal.npz', 'bytes': 501239, 'sha256': 'c00e0597ad9e7eaf150a6b999b8845456c2e617abd9f9bc88534c5c6bfdeb0d8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__028__random_1.npz', 'bytes': 505083, 'sha256': 'f454ae25030b4794beadff740651d8789415be7adbce087d76d8ac642c0509b6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__028__random_2.npz', 'bytes': 504332, 'sha256': 'cc48c8ff4392800103c84ae2b3b1932e2eac823ae69010805fdfab435be28791', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__031__bilateral.npz', 'bytes': 504443, 'sha256': '6186118d4a266c8b41e8e10b2b5c93014c4ecc432d3b79d515dd4750f5c9f828', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__031__frontoorbital.npz', 'bytes': 500770, 'sha256': '4ae7ed23ab4be10dd77e8158a69b14d80b42bf60c56e2611555638751c4de540', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__031__parietotemporal.npz', 'bytes': 499472, 'sha256': 'da536f645a3e59755379d95ea89bf0d8517181ba07b3dd50ae567eb182149055', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__031__random_1.npz', 'bytes': 503132, 'sha256': '14a05a77760a9cb2539ac6bd395c38889bd57a607931743165d22c2998455cc4', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
