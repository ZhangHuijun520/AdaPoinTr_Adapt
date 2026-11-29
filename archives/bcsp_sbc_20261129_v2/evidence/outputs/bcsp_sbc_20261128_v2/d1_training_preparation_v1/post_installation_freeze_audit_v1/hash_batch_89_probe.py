import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__006__random_1_labels.npz', 'bytes': 77759, 'sha256': 'faf36cfb9ffd835c964be706254c690bed97ffd56f1882c7d69f79564877033f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__006__random_2_labels.npz', 'bytes': 79086, 'sha256': '2f4b42a2c72fc79e89d9ca29bc6dd8f00cd3ad849b8db8187e6c73fa50c662e9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__bilateral_labels.npz', 'bytes': 74850, 'sha256': '7f48285a659b7f1a841a8a5b50c8ed2e973c1de773b6c8ba43d42ead2380d382', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__parietotemporal_labels.npz', 'bytes': 78096, 'sha256': 'd22a09a0e9c2860c579009216faa2d905cf029e84e81bb3fbda4973cde9bf272', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__random_1_labels.npz', 'bytes': 78818, 'sha256': 'ee6bd591d2672d30f997598cce342cd4e8f70173fd18bf1647662813ea7f863c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__009__random_2_labels.npz', 'bytes': 79022, 'sha256': '0dd860470d1e0398565e3d971555cad69f6ef5fe1664277c33bf249e27f6de75', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__012__bilateral_labels.npz', 'bytes': 74719, 'sha256': '33a711c2a75d322ec2100c1fd7bf478e52d7a7697a486245643066f559214a90', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__012__frontoorbital_labels.npz', 'bytes': 70996, 'sha256': '31696922275d5d8c77b83558b5db5d65de783b88a415ced9f83ca43563fa0618', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
