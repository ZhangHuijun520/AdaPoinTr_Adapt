import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__031__parietotemporal_labels.npz', 'bytes': 74509, 'sha256': 'c0b9553533fa8d8dcc77671bbad4d07a03e70049e8f34476463fed3087a6f7f8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__042__random_1_labels.npz', 'bytes': 78500, 'sha256': 'ea8da99a134e5ed68a52f440407822ec4e637c66dcbfc745845f43d09b4591b2', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__random_2_labels.npz', 'bytes': 77521, 'sha256': '1aae24daafc66c4abc32716ff3b8cee29a2b86274cf772789da1ee4440fed265', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/P1_fixed40_batches_v1.json', 'bytes': 83191, 'sha256': '6b6eeb2e684e1080bbaf5ec25be74eae0571401d4b7fbfc35f33ac654f6a71cb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/P1_remaining_call_ledger_v1.json', 'bytes': 23335, 'sha256': '04177af46ea357aa23c3ea7eac56d6f060f472468c0658e88a9a74f43df6292b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/SBC_P1_calibration_execution_request_mt93wz_v1.json', 'bytes': 178848, 'sha256': '84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/authorization_v1.json', 'bytes': 405, 'sha256': 'a81f301044f68d1a8425009a49119bcb0eb32266eab56399baa69fbdd6b4eefd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/bcsp_sbc_loss_v1.py', 'bytes': 8447, 'sha256': '31260f15cfa03e1936c6b2ae4135d0ac88a5d30dd64fa8bb8d265f97386d662e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
