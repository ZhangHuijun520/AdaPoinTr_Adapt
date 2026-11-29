import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__026__frontoorbital.npz', 'bytes': 502589, 'sha256': 'a2fb20b2c23c974463e38e78ef28e218e3c9837821b8e470f4ed2652658e816d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__028__parietotemporal.npz', 'bytes': 501239, 'sha256': 'c00e0597ad9e7eaf150a6b999b8845456c2e617abd9f9bc88534c5c6bfdeb0d8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__031__parietotemporal.npz', 'bytes': 499472, 'sha256': 'da536f645a3e59755379d95ea89bf0d8517181ba07b3dd50ae567eb182149055', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__034__parietotemporal.npz', 'bytes': 502186, 'sha256': '536183ae9cd7463d2407991fd7b54078d0ef4419f97978f396ec0417733f1c70', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__035__parietotemporal.npz', 'bytes': 504687, 'sha256': '28012a618489ae19856a501a4551e2fa47c4c81f77904f0a05f1f693a373eed2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__036__parietotemporal.npz', 'bytes': 504630, 'sha256': 'b4124ea24a6be591349dcee7bce7ff8d815577436a6ea91a92bb49c45e97e0b8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__038__parietotemporal.npz', 'bytes': 502067, 'sha256': '64b6f1dc001420bc56afb67fcea091956c80b3dd5bb49b11f094fd7d035dfa2f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__039__parietotemporal.npz', 'bytes': 504172, 'sha256': 'f976fee5ec3832d57cde31297692b4be75a57cc7067b9bd65e124a873fdc60cb', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
