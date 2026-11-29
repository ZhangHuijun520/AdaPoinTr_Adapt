import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__bilateral_8192.npz', 'bytes': 157452, 'sha256': '83abc16cc1fe4a3e3b62ad2e8df98926aad304e39ced75f4494f183204e8e081', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__frontoorbital_8192.npz', 'bytes': 155819, 'sha256': '60d9f24dbd83644072535cf494fb9a0e351eef6e750c1a28cb06bb2a2f24a8c3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__parietotemporal_8192.npz', 'bytes': 155159, 'sha256': 'eafa5221fff3ae751cbbff0708cab31e366878052832d8da43996190b68d84e0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__random_1_8192.npz', 'bytes': 156758, 'sha256': '44666b879789de12c671ff83e00229a2e9c31df9ff44876edb135eea5139ec86', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__025__random_2_8192.npz', 'bytes': 157159, 'sha256': '981276918a0cd52260392aac120cb798aac63a7a29c7bc5b1758f61de84f9a29', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__bilateral_8192.npz', 'bytes': 156986, 'sha256': 'c208956624cdc1f8f76e3d756861c6f7c2b24a444b3578c8117a5009df2056ac', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__frontoorbital_8192.npz', 'bytes': 156602, 'sha256': 'eddf72c9ec37c242de11edb97bb55c3b38ba894fbe57d685b406c96a34619686', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__parietotemporal_8192.npz', 'bytes': 156711, 'sha256': 'a4015bd697144f206c741517237f81b25aabc4d7c864a2c28ac6689bab898d5f', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
