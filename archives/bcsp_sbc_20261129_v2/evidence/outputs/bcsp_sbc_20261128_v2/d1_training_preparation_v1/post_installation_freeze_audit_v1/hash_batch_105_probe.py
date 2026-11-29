import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__frontoorbital_labels.npz', 'bytes': 72067, 'sha256': '33ad184d4a10fde10fb74c3d905b7c164d3cfc04dc100153403aeb4b1504173a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__parietotemporal_labels.npz', 'bytes': 74887, 'sha256': 'cea1ab887d05bbfbb79e676d1de14c8ca407aac186978059e00ae543851a2221', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__random_1_labels.npz', 'bytes': 79392, 'sha256': '8ea8b1456fc542567932ce8191ad4ad94c43112b72575069402759c0df976bd6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__random_2_labels.npz', 'bytes': 77521, 'sha256': '1aae24daafc66c4abc32716ff3b8cee29a2b86274cf772789da1ee4440fed265', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__bilateral_labels.npz', 'bytes': 75722, 'sha256': '6c97182fb493207a3f5b6f48890bdd8af90e113255d222e3c70f3405ad72f758', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__frontoorbital_labels.npz', 'bytes': 73663, 'sha256': '3a8d50b8d1f98bba0477091df2c9f03e833789ebfdcde79fc59583b2c7c77dbe', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__parietotemporal_labels.npz', 'bytes': 74679, 'sha256': 'd554d86572f33eaed7abfede46b94cd8c8ffaea74136c450ac3822181a0fe2e9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__random_1_labels.npz', 'bytes': 76073, 'sha256': 'b87f59e6424ea5aad48d82eb8b377f7cbbe8379f7c2521b315cd816dc7db9e12', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
