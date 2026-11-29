import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_training_foldc_8192_seed0_v1/static_training_config_v1.json', 'bytes': 2024, 'sha256': '86dbbb7b216a932209abd446bdd28408ad5327433834336f2584b087c1b35647', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lqi_cuda_20261111_v1/bcsp_lqi_decoder_v1.py', 'bytes': 6053, 'sha256': '92a52949ec037edd13bac7bfae7395bfafad84c5ffc204e1d178ea1f68507ea8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lqi_cuda_20261111_v1/bcsp_lqi_factory_v1.py', 'bytes': 3864, 'sha256': '56d4cbe89660106f255a0d58e28c7cbaf38374c7788219d5a21779bd97aaf106', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/bcsp_oasg_head_v1.py', 'bytes': 2508, 'sha256': 'ee92fbca3ee04bfde3c2921526bef640ca6151354acfa64029beb84b6c7b5d93', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_p2_20261124_v1/oasg_p2_worker_v1.py', 'bytes': 13035, 'sha256': '1622238a71861c842617733c9d5e1c47a1bb22b02491f0e0a48369997d651dfb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_oasg_seed2_b_d_20261124_v1/bcsp_oasg_entry_seed2_v1.py', 'bytes': 9891, 'sha256': 'ef64b942396ab7ba52b3cd7aa4ab41e2b0f77dceda3a6832cd086b4312f3c15f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__000__bilateral_labels.npz', 'bytes': 76134, 'sha256': 'fabede6e1e970e151f983e3ad17951668fff8e3f49f5399c801bcc4e4b0759a5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/labels/train__001__bilateral_labels.npz', 'bytes': 75386, 'sha256': '2c08c6ec4adffd762d8259510cd26a145625f89c33b142d7d6646db7cede76d8', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
