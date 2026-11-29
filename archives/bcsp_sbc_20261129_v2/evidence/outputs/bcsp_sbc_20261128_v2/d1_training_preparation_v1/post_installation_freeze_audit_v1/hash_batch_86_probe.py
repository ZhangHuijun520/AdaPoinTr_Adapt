import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__024__random_2_labels.npz', 'bytes': 75765, 'sha256': 'e693cbce9ad15e9e271b46dbeb2fdc19b11186be55fe52070ba0a1c3e752b03d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__025__random_2_labels.npz', 'bytes': 74115, 'sha256': 'c5c34df313d98ae5be9e698efdf57be62650c453fb0d54aa525774a121015902', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/oasg_sf_native_v2.py', 'bytes': 21010, 'sha256': '0d1f30ac43fb6b5002429100bafd54e117156f9a40989e153aaf3da4c7c9a3d5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot_support_v1.py', 'bytes': 3102, 'sha256': 'ce0db7b1bc2e3d6b4a9b8b59c714523df39514f7b771f3eab6c8007caa90d13b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/sbc_constructor_adapter_v1.py', 'bytes': 2718, 'sha256': 'caa4acbecb1ced54289b32fe3a28ce9b5d36157941739593124b1007da044594', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/bcsp_sbc_fc_capture_v3.py', 'bytes': 8007, 'sha256': '5afd7d5775ca66349e1756abcb17405359c6f7364a1327820c0f953a0231474b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__000__frontoorbital_labels.npz', 'bytes': 68331, 'sha256': 'a7bbe30f0deb8d4f83dafead6e0a906d5f616d1668e79e23b259600e1ddc25f6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__000__parietotemporal_labels.npz', 'bytes': 72478, 'sha256': 'd0090f93bc44e582f44021328594b8acfb55df75957c1ba083c30b82d609cb71', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
