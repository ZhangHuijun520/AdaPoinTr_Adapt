import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__099__random_1_labels.npz', 'bytes': 73318, 'sha256': 'ebcf10a181b604ac310e09e8820994440fa4588fec251ce744b5f58c2cd1d7e9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__099__random_2_labels.npz', 'bytes': 74273, 'sha256': '3670d8a4d4b47f2715737ac0729eba447039b25ee36d43dc2499b6b3f7827d9e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__bilateral_labels.npz', 'bytes': 76205, 'sha256': 'f39744800383ebbddbe52b9284d7606c21e7dbf4fb57338f389edaf0003d99fb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__frontoorbital_labels.npz', 'bytes': 73945, 'sha256': '824fb319c05349efbc9ebbe8d5e9b48655e39ca3b0539a3619aa498c0184f0b9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__parietotemporal_labels.npz', 'bytes': 77791, 'sha256': '9219d1bcf2c9e8d7f69615212c5404bb7f0d4c578c1b5e293846b3d522327427', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__random_1_labels.npz', 'bytes': 78155, 'sha256': 'ee5eef2d2645a968a72deebdd1c3fb33e55c1a98cec29cf7530189cc853f8566', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__102__random_2_labels.npz', 'bytes': 75594, 'sha256': '545c85167e47d7a2233c1a7ec0446e1e239c57027e5bb12979328e01a671aea6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__105__bilateral_labels.npz', 'bytes': 75450, 'sha256': 'a2c8b10fb922668633626aef332799a0b02128e1c68fcd7f6cc166307fdb1211', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
