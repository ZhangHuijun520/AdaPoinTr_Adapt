import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_training_foldc_8192_seed0_v1/static_training_config_v1.json', 'bytes': 2024, 'sha256': '86dbbb7b216a932209abd446bdd28408ad5327433834336f2584b087c1b35647'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_D_seed2026112102_a7jkrj_v1/ckpt-last.pth', 'bytes': 478859115, 'sha256': '90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/tools/runner.py', 'bytes': 32455, 'sha256': 'e378ab4ab7a26f6b370b4263788ca51e413b47ca3827cf404dd6ac4d9aaa0f32'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/models/Transformer_utils.py', 'bytes': 52026, 'sha256': 'cd562e02755ffd46382cc539cdb361225b844b12e89df9d98741d37238a6bf5f'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_geov1_isolated_preflight_v3/tools/bcsp_runtime.py', 'bytes': 7320, 'sha256': '8cbb5389e074347f6bf6e776755d22bbdaedaf5dba5102d51866d1b1e49b3615'}];out=[]
for r in rows:
 p=Path(r['path']);assert not any(x.is_symlink() for x in (p,*p.parents))
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_size==r['bytes'],str(p)
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest()))
print(json.dumps(out))
