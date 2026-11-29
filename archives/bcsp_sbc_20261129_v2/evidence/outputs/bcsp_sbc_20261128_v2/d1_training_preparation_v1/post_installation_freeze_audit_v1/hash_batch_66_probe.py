import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__073__frontoorbital.npz', 'bytes': 501180, 'sha256': 'b81c04b5b2e8f72c1fdf5c5a5a907ea22c969802a750939aa51174f835a23395', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__073__parietotemporal.npz', 'bytes': 504803, 'sha256': '7db7c7266cc6dfd8c8cc0cea8461e955767c88031e1b525fb3700967ab90140e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__073__random_1.npz', 'bytes': 505113, 'sha256': '242c4574df68f4ef61594b34a88734c825e72bee4766d1f50cefd18a1c0ca632', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__073__random_2.npz', 'bytes': 504053, 'sha256': '5017942dfbcb6fe270e72225be262308ca507b6b6ec22d3aaf9b5fde776a398b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__074__bilateral.npz', 'bytes': 504592, 'sha256': '39537bc4ce991798ebe71bbb0fbb6b5cdec669c884b38a67db2a58e94e90f272', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__074__frontoorbital.npz', 'bytes': 499324, 'sha256': 'eb80536c69d5e60352a00a15c48192668b57e535e46b9490165e2eb1496b05eb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__074__parietotemporal.npz', 'bytes': 503362, 'sha256': '2fbf7c73db0d8cbf87e3eb0683260ee929b3370aded21d6af81750bc64866870', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__074__random_1.npz', 'bytes': 503906, 'sha256': '5d7fc067b06e2c90a4a882718d1302a5854283a74dc7bb42ab084321c1576759', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
