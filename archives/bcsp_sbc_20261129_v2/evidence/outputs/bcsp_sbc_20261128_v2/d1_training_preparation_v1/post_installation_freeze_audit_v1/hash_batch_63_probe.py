import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__063__parietotemporal.npz', 'bytes': 501221, 'sha256': '32f8b4cc027212c6a4e76bc871740fa2bfd5ae47d54a4e759e96b113190de34f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__063__random_1.npz', 'bytes': 502011, 'sha256': 'd9d9709c3ed9b554cf0e0f8f3667567469c00b049b319aed9256e5a3624fd900', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__063__random_2.npz', 'bytes': 502984, 'sha256': '5412076e64a00df5d47004c55bbd3411766dac8bc700c939d1271324489172c2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__066__bilateral.npz', 'bytes': 504757, 'sha256': '17924a366a25d098603f93b44e2648086e1643a19674de83f832afdb147623e4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__066__frontoorbital.npz', 'bytes': 502269, 'sha256': '9f56b15f107e9d9a67556fb0b01283c8375eb3ca5fe7490fa2662dc286898547', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__066__parietotemporal.npz', 'bytes': 502675, 'sha256': '23b4bc648784ce467ac4071b91bfe41e4a70cf1a74c3aa7a3dd332d0476c22bc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__066__random_1.npz', 'bytes': 503642, 'sha256': '9ae86b8567ed3e3449a6edf0db332d75b61d65300920821f1ae3e376525643a6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__066__random_2.npz', 'bytes': 504806, 'sha256': '39dd624ca9b703d2d8bf48de5bc320c4c9d7ac5b45d611a5c73217630396e2dd', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
