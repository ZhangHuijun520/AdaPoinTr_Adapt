import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__038__bilateral.npz', 'bytes': 504711, 'sha256': '4570d52041680f019059f819e98989f48cf2ad576cde707f7db37f1dd07298ee', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__038__frontoorbital.npz', 'bytes': 499652, 'sha256': '97ff4eb61978a80025fce1ffc3db627410d2e89aa596d53d781354e2cd71ed02', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__038__parietotemporal.npz', 'bytes': 502067, 'sha256': '64b6f1dc001420bc56afb67fcea091956c80b3dd5bb49b11f094fd7d035dfa2f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__038__random_1.npz', 'bytes': 504178, 'sha256': '05f6b96f720ba8d94550c027d916b0f095c55bc4a39c0a3ed42160e02676b6d5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__038__random_2.npz', 'bytes': 504750, 'sha256': 'a2d569f021933eb39ddc1f23d635c5054c7beb718ae4581cbb6719588de5d446', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__039__bilateral.npz', 'bytes': 504146, 'sha256': '46d0a477aa05990514edb77919991a3830a436cefab1d75006954cb53bfa665a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__039__frontoorbital.npz', 'bytes': 502351, 'sha256': '7ffe1ceca0a754ac584ee5abe54927d91007b2021997b212c1fc0982c9b35b03', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__039__parietotemporal.npz', 'bytes': 504172, 'sha256': 'f976fee5ec3832d57cde31297692b4be75a57cc7067b9bd65e124a873fdc60cb', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
