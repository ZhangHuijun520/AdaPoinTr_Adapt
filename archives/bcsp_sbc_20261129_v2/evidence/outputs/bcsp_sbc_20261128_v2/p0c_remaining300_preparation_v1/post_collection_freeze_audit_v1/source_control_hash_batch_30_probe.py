import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__random_1_labels.npz', 'bytes': 79392, 'sha256': '8ea8b1456fc542567932ce8191ad4ad94c43112b72575069402759c0df976bd6'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__random_2_labels.npz', 'bytes': 77521, 'sha256': '1aae24daafc66c4abc32716ff3b8cee29a2b86274cf772789da1ee4440fed265'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__bilateral_labels.npz', 'bytes': 75722, 'sha256': '6c97182fb493207a3f5b6f48890bdd8af90e113255d222e3c70f3405ad72f758'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__frontoorbital_labels.npz', 'bytes': 73663, 'sha256': '3a8d50b8d1f98bba0477091df2c9f03e833789ebfdcde79fc59583b2c7c77dbe'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__parietotemporal_labels.npz', 'bytes': 74679, 'sha256': 'd554d86572f33eaed7abfede46b94cd8c8ffaea74136c450ac3822181a0fe2e9'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
