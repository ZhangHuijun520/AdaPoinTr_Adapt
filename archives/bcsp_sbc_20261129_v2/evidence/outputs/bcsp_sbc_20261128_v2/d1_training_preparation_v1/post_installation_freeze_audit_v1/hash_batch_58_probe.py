import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__049__parietotemporal.npz', 'bytes': 504578, 'sha256': '3ab3bd4e9b0174ad9fa26b595ff2b2b38603c68d7ad7839cd0a2a8cb92c75d33', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__049__random_1.npz', 'bytes': 505268, 'sha256': '10bedb1d32a0599149a00166b1d18819dff0af4cfb546e03c4ca572e711d1d91', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__049__random_2.npz', 'bytes': 503674, 'sha256': '4fc4ab8f32f655393a0e15c6d82f5830b45c39010ac13ed2826f74467507e34d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__051__bilateral.npz', 'bytes': 504297, 'sha256': '58f2bf09bda292020cd7cf6a820f9f3649f2f9102386e20bba3a24c9810b573b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__051__frontoorbital.npz', 'bytes': 500924, 'sha256': 'fcc5584d8a2715afa54423bcc5402f7a6d826d4e8f4b0fcf892ff4f70d67456e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__051__parietotemporal.npz', 'bytes': 502737, 'sha256': '0ea2771918c2a40c3db27f8b75ff895236253808795e55431dc89beb4290d536', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__051__random_1.npz', 'bytes': 503567, 'sha256': '13e28e5ffdbcbe181e5526f37dceb7e365afcc5546b493f60494d63e500f8f1b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__051__random_2.npz', 'bytes': 503885, 'sha256': '5a77c515da624a10c42b2e0436f92e35931e7b1da66e582b6cc97f30ec3db020', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
