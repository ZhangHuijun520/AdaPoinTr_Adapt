import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__111__random_1_labels.npz', 'bytes': 75920, 'sha256': 'd4dbd877161205c727d31dc120f93f3649d55ec352221b04286dddd0f259bd42', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__111__random_2_labels.npz', 'bytes': 77074, 'sha256': 'f744f727d6a884dd4d0451e562807439501f86def60e78e7cab24823a466cbee', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__bilateral_labels.npz', 'bytes': 78929, 'sha256': 'f80feb5dbafab9eb3b8705433f0d3f31edf3543ed68c5bf52da4f66e74034687', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__frontoorbital_labels.npz', 'bytes': 73242, 'sha256': 'a7dfbac1b4556070aa295bceec49b95a2b6a5a8e1d29d3b0f78ee211e0584f53', 'kind': 'installed'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__112__parietotemporal_labels.npz', 'bytes': 77506, 'sha256': '622a059cb4ea7b1c76b23748c6fb40b26e1f6fa3c74cd68bc30ff4de5b02f61c', 'kind': 'installed'}];out=[]
for r in rows:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 digest=h.hexdigest();assert digest==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=digest,uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
