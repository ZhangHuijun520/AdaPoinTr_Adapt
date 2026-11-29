import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/selective_scan_cuda.cpython-310-x86_64-linux-gnu.so', 'bytes': 526135264, 'sha256': '5e6a5bfabe7628720631568ec364426e6066da9a9a0946302ebe9fb86f4aa58c', 'kind': 'reused'}, {'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/timm-1.0.27.dist-info/METADATA', 'bytes': 40196, 'sha256': 'b6ecaedbcaea5d0d5e431983c3df8e05113a51a2dad062e51dab0500ac6f2bb4', 'kind': 'reused'}, {'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/torch-2.4.1+cu118.dist-info/METADATA', 'bytes': 26707, 'sha256': '11606497a9792f0d040ad062064ee1c024dde8b10fc38bed361134d0b7ec429a', 'kind': 'reused'}, {'path': '/opt/conda/envs/adapointr-mamba/lib/python3.10/site-packages/torch/version.py', 'bytes': 248, 'sha256': 'b10649fd636e7404398d608b84a2cacc6645e3952f043b439d4c50c95a26a1b5', 'kind': 'reused'}, {'path': '/home/jovyan/SBC_P1_pcap_continuation_mt93wz_transport_v1.tar.gz', 'bytes': 30359, 'sha256': '95a357475e4afd743137ae897dda6c6e86ab9fe2a2a65d735dd692e4815477da', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_P1_pcap_continuation_mt93wz_transport_v1.tar.gz.sha256', 'bytes': 118, 'sha256': 'e92cb18107654ffc5144619031509523fccaf9eb90b9af0c0ab8720be62fdb21', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_P1_pcap_continuation_mt93wz_transport_v1.tar.gz.size', 'bytes': 6, 'sha256': '7ccd87cd22ab3b0819571e689e0a34c03c8a0e456507f4b3d196b430d34ef21a', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/authorization_v1.json', 'bytes': 417, 'sha256': '1a8292e9a9fdcdefe2899ca0cd5194245a237e062c038348b9031d38d0d27f11', 'kind': 'control'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes']
 if r['kind'] in ('installed','control'):assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
