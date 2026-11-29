import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/bcsp_sbc_fc_capture_v3.py', 'bytes': 8007, 'sha256': '5afd7d5775ca66349e1756abcb17405359c6f7364a1327820c0f953a0231474b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__003__bilateral_labels.npz', 'bytes': 74550, 'sha256': '63f687116af7c37c2c694e28f32dbb1305c9faf4f54b96dc3731aa41d923da9e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__006__bilateral_labels.npz', 'bytes': 75669, 'sha256': '3d1d94b99a6f48e5254875dfa0c567bc8eca5f217e46d94a3092daeaeb486f0f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__bilateral_labels.npz', 'bytes': 74850, 'sha256': '7f48285a659b7f1a841a8a5b50c8ed2e973c1de773b6c8ba43d42ead2380d382', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__012__bilateral_labels.npz', 'bytes': 74719, 'sha256': '33a711c2a75d322ec2100c1fd7bf478e52d7a7697a486245643066f559214a90', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__013__bilateral_labels.npz', 'bytes': 77755, 'sha256': '04061689255102b1c2f8385a8f28c21aeaa5fb87922b6f9c9239657a78df3b0a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__017__frontoorbital_labels.npz', 'bytes': 72970, 'sha256': '4aaa4c0a37dd59a40d024a066d650ba0983757f79dafe226f311a92051ef5a21', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__018__frontoorbital_labels.npz', 'bytes': 72528, 'sha256': '403b8133114de7be097378ff49c1399968f8ac136acb06926306c5caedc915bb', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
