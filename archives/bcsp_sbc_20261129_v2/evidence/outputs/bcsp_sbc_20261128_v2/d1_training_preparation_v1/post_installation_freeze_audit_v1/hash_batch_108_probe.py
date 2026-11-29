import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__bilateral_labels.npz', 'bytes': 75880, 'sha256': '605af5de5c25e06a05cb92799b97a93e4350c4e681bdfdff7dab698972e65923', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__frontoorbital_labels.npz', 'bytes': 72604, 'sha256': '94fcd847c69197a9da6edd25fbbf5c82c506121f2a3994877974bb67805d9474', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__parietotemporal_labels.npz', 'bytes': 75515, 'sha256': '5c347630850232463d5795efe8dc14d6b1574977853ffb5c2520c4b3ab4c7174', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__random_1_labels.npz', 'bytes': 76501, 'sha256': 'b882be1a6ec6c176abc9343b572ef6c1e6baf6305121d3b8935d0cfe66d0cf18', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__067__random_2_labels.npz', 'bytes': 75794, 'sha256': '3fc477696e155ef940409012a7106b533c0e9852bd73a4a6eb7561752b1c1a1b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__071__bilateral_labels.npz', 'bytes': 75814, 'sha256': 'f094f8f648e4834954e1908125e0dac827fe129aa35b644a1bd1846e52be97d1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__071__frontoorbital_labels.npz', 'bytes': 70939, 'sha256': 'c0f1e8546204545741bf485a27fdc4117968781d82daff9623a4a78e0c8e1646', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__071__parietotemporal_labels.npz', 'bytes': 78176, 'sha256': 'cde4b4b30259c5f84a6bc3f64198a10be1ada23aeb3d265d3a0657c148218cd0', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
