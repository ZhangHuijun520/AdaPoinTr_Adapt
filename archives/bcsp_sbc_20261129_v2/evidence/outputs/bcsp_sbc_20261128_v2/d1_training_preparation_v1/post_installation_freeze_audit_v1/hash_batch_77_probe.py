import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__107__random_2.npz', 'bytes': 504615, 'sha256': 'dd3b6fa6fa8d3bd713b03d83509b625efce10e8153ca446bff9a58d6312a00b2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__109__bilateral.npz', 'bytes': 505264, 'sha256': 'af9d71e466a642d32b89c41adfa3af794ff67c22e0072fd8c627b7854159e37a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__109__frontoorbital.npz', 'bytes': 500540, 'sha256': 'aee8208afaa8e0e2f90aaeddabd76a7d63a2cbbeaeb4816463067ffe0bcdaa15', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__109__parietotemporal.npz', 'bytes': 502533, 'sha256': 'f96eac234315ac5995baa519306eaeb8b97c95e3aa368081a7fa0089e7f2eead', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__109__random_1.npz', 'bytes': 504109, 'sha256': '076c7fcfe7fc481c020c31f1ab385e1394d14a0744dfeebe4be0f967d0805cf1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__109__random_2.npz', 'bytes': 502747, 'sha256': 'd2b625af32ee1d1dffe2001ed61b32706ca7bbc89e6eed7e4f52dbaac25c41a1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__110__bilateral.npz', 'bytes': 504726, 'sha256': '6086a92f72a2e92a51eb2e466e184366c501722e0fdd606d1b8d4ec9a6ff068e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__110__frontoorbital.npz', 'bytes': 502827, 'sha256': 'd677526aea2c8d6821d920c30783868e10999ea57739b6c5e3d7faca9340d543', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
