import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/sbc_p1_continuation_entry_v1.py', 'bytes': 10146, 'sha256': 'ab6c5303af0e25802ff4667b7a1d66cd89f613dbb97f0535fc636065b4148d68', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/sbc_p1_continuation_core_v1.py', 'bytes': 10637, 'sha256': '11d7ee86e13af0f13424ad2fa35e3a35dcdfc7b3362167bd2a55805178da9b35', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/bcsp_sbc_loss_pcap_v2.py', 'bytes': 8525, 'sha256': 'b74b10e64002c6f10cf12e99829dd5b83de1c1ed4a890ccf36191425e65f00dc', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/P1_amendment_call_budget_v1.json', 'bytes': 8623, 'sha256': 'bba8d23766da3692b43aeb06b4a6fd0103a4b2ce9b6b6f704dd7c6a9464fa1c9', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/frozen_calibration_reuse_v1.json', 'bytes': 21096, 'sha256': '7d5e6e9a51e8e015c0f789031497188f079623c0b9b600e651fd7c783610394c', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json', 'bytes': 70053, 'sha256': '3e875892714b6fef8beb15e7f153c48c69251da56d53a4c3fe63a5a8191186eb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__bilateral_8192.npz', 'bytes': 158057, 'sha256': '90f41c3044029658eccde2d7e3f3182b6aac9f2af5fa3977c7d723af95acec98', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__bilateral_8192.npz', 'bytes': 157079, 'sha256': 'a8afe1793a9338478662b1d9b18df2bedb337dd60c3bf133c1c4284b7a22654e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
