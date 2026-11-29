import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__006__random_1_labels.npz', 'bytes': 77759, 'sha256': 'faf36cfb9ffd835c964be706254c690bed97ffd56f1882c7d69f79564877033f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__006__random_2_labels.npz', 'bytes': 79086, 'sha256': '2f4b42a2c72fc79e89d9ca29bc6dd8f00cd3ad849b8db8187e6c73fa50c662e9'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__bilateral_labels.npz', 'bytes': 74850, 'sha256': '7f48285a659b7f1a841a8a5b50c8ed2e973c1de773b6c8ba43d42ead2380d382'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__parietotemporal_labels.npz', 'bytes': 78096, 'sha256': 'd22a09a0e9c2860c579009216faa2d905cf029e84e81bb3fbda4973cde9bf272'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__random_1_labels.npz', 'bytes': 78818, 'sha256': 'ee6bd591d2672d30f997598cce342cd4e8f70173fd18bf1647662813ea7f863c'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
