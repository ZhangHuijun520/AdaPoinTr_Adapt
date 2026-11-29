import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__001__bilateral_labels.npz', 'bytes': 75386, 'sha256': '2c08c6ec4adffd762d8259510cd26a145625f89c33b142d7d6646db7cede76d8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/oasg_sf_native_v2.py', 'bytes': 21010, 'sha256': '0d1f30ac43fb6b5002429100bafd54e117156f9a40989e153aaf3da4c7c9a3d5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot_support_v1.py', 'bytes': 3102, 'sha256': 'ce0db7b1bc2e3d6b4a9b8b59c714523df39514f7b771f3eab6c8007caa90d13b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v2/sbc_constructor_adapter_v1.py', 'bytes': 2718, 'sha256': 'caa4acbecb1ced54289b32fe3a28ce9b5d36157941739593124b1007da044594', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/bcsp_sbc_fc_capture_v3.py', 'bytes': 8007, 'sha256': '5afd7d5775ca66349e1756abcb17405359c6f7364a1327820c0f953a0231474b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__017__frontoorbital_labels.npz', 'bytes': 72970, 'sha256': '4aaa4c0a37dd59a40d024a066d650ba0983757f79dafe226f311a92051ef5a21', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__frontoorbital_labels.npz', 'bytes': 72528, 'sha256': '403b8133114de7be097378ff49c1399968f8ac136acb06926306c5caedc915bb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__028__parietotemporal_labels.npz', 'bytes': 73707, 'sha256': '250584cd6218edc5b418f7031b14194367ac215fcd416dd7679f9e6d91e58ef2', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
