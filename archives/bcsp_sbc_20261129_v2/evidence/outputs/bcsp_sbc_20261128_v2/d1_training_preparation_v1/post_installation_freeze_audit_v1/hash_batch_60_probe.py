import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__055__random_1.npz', 'bytes': 504878, 'sha256': 'f4de3e143ffbc0a02ca84f189926362fec5034a6d216259f5d32249253e100ac', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__055__random_2.npz', 'bytes': 504890, 'sha256': 'b133635274649f46bf310413e7b856596b4fbbd25ea88650d9443638a4e99b33', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__056__bilateral.npz', 'bytes': 504879, 'sha256': '4f87df560256616207ed7f2e0a04f9f425da3a87b1bcfc23e9ddd2a05f915c5a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__056__frontoorbital.npz', 'bytes': 501796, 'sha256': '1d25fa91ecbb48b151e000f96649785fc3472ba3f9053d50fdd85a1d61e4be12', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__056__parietotemporal.npz', 'bytes': 503146, 'sha256': 'c8cafdd6fa132f0c6b2ab85c6f7fef5e98c0e02b8910ba695029684eb251b293', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__056__random_1.npz', 'bytes': 505258, 'sha256': 'ff2c6c8dff21628235ca1bc5ff1cb254f1b3c24add28ffba53f32210eb7143b2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__056__random_2.npz', 'bytes': 504832, 'sha256': 'f9f398154ad2b1a54c305d52a1520c3525b966a782790f32c9979789f41e5335', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__057__bilateral.npz', 'bytes': 504833, 'sha256': 'f6add9688906d45b4fb3035af9e693b95bfe4a62e811d32cda3213baf452f9c8', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
