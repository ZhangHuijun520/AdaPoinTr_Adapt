import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__053__bilateral.npz', 'bytes': 504214, 'sha256': '5a7df5cd3bed611520cd497071ad8c3501c6f774ae289b66ee944f45fe7b0885', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__053__frontoorbital.npz', 'bytes': 499908, 'sha256': '25860d38c77e015a8821b59e87b09a57ebf0df006a86e153ca4b9f99aac0a94a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__053__parietotemporal.npz', 'bytes': 504383, 'sha256': '5c8c5d788f0be2a0a469c73dcae13803334e8d5209d2771114ea753bc89a881e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__053__random_1.npz', 'bytes': 503897, 'sha256': 'c9b7d019656f50b7f7eb7b9242f23333ed25048a7345ababe3c5c8e37d813a69', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__053__random_2.npz', 'bytes': 503880, 'sha256': 'ae17ae435f335e5057c6dc54d0a2dc2d4aa11ccd8f7c3f66d267d4695fdcbf1e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__055__bilateral.npz', 'bytes': 504243, 'sha256': 'd4e4937c67a4e4c83a8e8d235a0fd1a29d3fe1bb6504d610f5a6303fd367f094', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__055__frontoorbital.npz', 'bytes': 502062, 'sha256': '1564d3182aa7a143da72eb609e8a76bb36752c67332a88fe43af71e79c8d897b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__055__parietotemporal.npz', 'bytes': 503196, 'sha256': '6dd8c37065bf481b413f99a283aafd1cb5e5d4ef9131bd67145acb846684f1d3', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
