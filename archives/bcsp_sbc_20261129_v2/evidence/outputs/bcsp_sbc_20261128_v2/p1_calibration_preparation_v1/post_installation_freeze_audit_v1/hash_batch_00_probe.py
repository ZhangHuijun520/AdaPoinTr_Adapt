import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/sbc_p1_entry_v1.py', 'bytes': 11407, 'sha256': '77d426b846459429bc50bcdab646de0c95aa92152749879d2012ca4b9ca90bb0', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/sbc_p1_core_v1.py', 'bytes': 10171, 'sha256': '1f6d75c33c35f97fa1eca7a1c67e7b3a4922dfc7d88f6bec07274fead20c4217', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/sbc_p1_launcher_v1.py', 'bytes': 1379, 'sha256': '0a2d6db19d0d44b2989eff7d61c1e9d672798bcb5ef264492393593fc2f17ead', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/bcsp_sbc_loss_v1.py', 'bytes': 8447, 'sha256': '31260f15cfa03e1936c6b2ae4135d0ac88a5d30dd64fa8bb8d265f97386d662e', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/P1_fixed40_batches_v1.json', 'bytes': 83191, 'sha256': '6b6eeb2e684e1080bbaf5ec25be74eae0571401d4b7fbfc35f33ac654f6a71cb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/P1_remaining_call_ledger_v1.json', 'bytes': 23335, 'sha256': '04177af46ea357aa23c3ea7eac56d6f060f472468c0658e88a9a74f43df6292b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/SBC_P1_calibration_execution_request_mt93wz_v1.json', 'bytes': 178848, 'sha256': '84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__000__bilateral_8192.npz', 'bytes': 158057, 'sha256': '90f41c3044029658eccde2d7e3f3182b6aac9f2af5fa3977c7d723af95acec98', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
