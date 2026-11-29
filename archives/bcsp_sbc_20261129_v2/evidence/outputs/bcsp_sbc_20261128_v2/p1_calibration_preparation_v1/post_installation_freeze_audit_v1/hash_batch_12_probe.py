import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__041__parietotemporal.npz', 'bytes': 503421, 'sha256': 'e0f6a8acf26e160f6f8b9a1bd65c3ca01c6a4bb2cf2b62bdaea654b895ce8298', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__042__random_1.npz', 'bytes': 504885, 'sha256': '5d7f4aba59a2e37d5795cebf97b27abb4128280ae3d50568418dae09da6b9397', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__045__random_1.npz', 'bytes': 505012, 'sha256': 'e259a9bb25107c055718ff72599910b65b433bf7b77118a55f5b4669d929da41', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__047__random_1.npz', 'bytes': 504707, 'sha256': 'c3fbf3a8821cbd415c227f3c661df88fe471e3114dde68dac5cd03496fd974cf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__049__random_1.npz', 'bytes': 505268, 'sha256': '10bedb1d32a0599149a00166b1d18819dff0af4cfb546e03c4ca572e711d1d91', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__051__random_1.npz', 'bytes': 503567, 'sha256': '13e28e5ffdbcbe181e5526f37dceb7e365afcc5546b493f60494d63e500f8f1b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__053__random_1.npz', 'bytes': 503897, 'sha256': 'c9b7d019656f50b7f7eb7b9242f23333ed25048a7345ababe3c5c8e37d813a69', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__055__random_1.npz', 'bytes': 504878, 'sha256': 'f4de3e143ffbc0a02ca84f189926362fec5034a6d216259f5d32249253e100ac', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
