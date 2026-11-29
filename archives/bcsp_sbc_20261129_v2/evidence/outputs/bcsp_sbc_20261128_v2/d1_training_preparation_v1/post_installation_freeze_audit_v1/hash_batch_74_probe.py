import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__094__bilateral.npz', 'bytes': 503048, 'sha256': '47561599a75c3111378245085fc02ccf455abbd86dc897af9df765150c540c52', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__094__frontoorbital.npz', 'bytes': 501454, 'sha256': '9aa289cc982016b795a7c9bc71d2626d4c6484746571a168aedf42c254b8cf40', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__094__parietotemporal.npz', 'bytes': 501702, 'sha256': 'a83eef2a07988974ff51a6d8e2145dc26ddeefab6b257fb63940d13b33db8e80', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__094__random_1.npz', 'bytes': 503197, 'sha256': '67af49a0a4f0415752fe5b20223e45158061c6ca451ac57a9fddcd9f789520e8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__094__random_2.npz', 'bytes': 500551, 'sha256': '5262087b3c0c5b5693fd264aa150523400f50be9f6ee923271695cf69e71a06d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__099__bilateral.npz', 'bytes': 504218, 'sha256': '56ae0fcce9a8af8f99b69d838596105b44cf10855d19b9bbb8eed4b2d571aa7c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__099__frontoorbital.npz', 'bytes': 501626, 'sha256': '169e5f4019abd9d92c9d97a9c19fe41e79a90bad7973665283f89b39c7aecfe0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__099__parietotemporal.npz', 'bytes': 501562, 'sha256': '83e6941b1a60f42749764d9085799c4e64159805e945275bd45b5b24599b2b9a', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
