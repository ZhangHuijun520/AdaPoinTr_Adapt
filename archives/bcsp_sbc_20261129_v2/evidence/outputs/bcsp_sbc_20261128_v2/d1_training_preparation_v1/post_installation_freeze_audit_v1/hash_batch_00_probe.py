import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/sbc_R_D_training_entry_v1.py', 'bytes': 10036, 'sha256': '979c853ac4ffed1722d48cd27010816419af0311e6040cb171f6fa9fef2acb4e', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/sbc_fc_training_core_v1.py', 'bytes': 6103, 'sha256': '3415330b156fb329ebcb356b84d15ade233ae3373c693b625871237b3dc120ed', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/bcsp_sbc_train_adapter_v1.py', 'bytes': 3260, 'sha256': '285e006e6d5c64aeec406da16345e7563934efd5580cb0f06478af1d7202e89f', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/D1_shared_contract_v1.json', 'bytes': 3109, 'sha256': '229b31cea649fb3229088459cb6615d7d7ca6ba306d2a8d2d7b20b84835fc2eb', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/D1_shared_order_v1.json', 'bytes': 503970, 'sha256': 'abdaf19e6cc1a870d9289e200c85d0f7416840967f1cfa6325c901923e048ce9', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/D1_shared_initial_state_v1.json', 'bytes': 104491, 'sha256': 'a629dba6789c0436c35e64b23724bc9eec3e8d5d6c6ebcc055c74667b6d69d5b', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/D1_training_asset_manifest_v1.json', 'bytes': 518445, 'sha256': 'b0b573e42acb86dfdd3fc016262f2ccb2a87061e2b6c2515c5c3963983a20b1a', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1/D1_shared_lambda_freeze_v1.json', 'bytes': 1651, 'sha256': '671a4a2248bf8460895b82ad4ea25089f2e7745d9406962570b7d3fee2221a97', 'kind': 'installed'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
