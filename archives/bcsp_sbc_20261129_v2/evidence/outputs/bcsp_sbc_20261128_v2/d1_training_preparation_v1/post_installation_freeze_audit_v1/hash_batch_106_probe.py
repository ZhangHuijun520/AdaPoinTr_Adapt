import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__random_2_labels.npz', 'bytes': 75363, 'sha256': 'c6f531f47f46e4fb6ad3249a6d5e1b0411d8a17f87b471b6e0cbc76cefff613e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__061__bilateral_labels.npz', 'bytes': 75613, 'sha256': '4cc3798c2176a16da9895a4c8e1e3b34ef86c0dc1c7b67b68e3b335b4e54708c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__061__frontoorbital_labels.npz', 'bytes': 73001, 'sha256': 'ec20b99a2837c5a68512545ddc14048330c4992ffcec373bc9f57475faf4a8c0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__061__parietotemporal_labels.npz', 'bytes': 75591, 'sha256': '24df4e92bde7d9c8fac69070480654dbc216bdfa0d5daf22a00dcb6c7eb44ecc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__061__random_1_labels.npz', 'bytes': 78612, 'sha256': '43d20a65147087cd5c864b8b80d2f6f33028c1b9eb4f4724fe2c79be3849142b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__061__random_2_labels.npz', 'bytes': 76271, 'sha256': 'a442855ff6361838297b7981e2829b77327fccc792d0763fd892fdd17437543a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__063__bilateral_labels.npz', 'bytes': 75660, 'sha256': 'b71c5f734152f0dd996ef9d888f58c475c574551f8b807d5a005ee8d2ce81668', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__063__frontoorbital_labels.npz', 'bytes': 72616, 'sha256': '6907d5684f5ebb0790c09f9ac775fab0b36020b21c0089ca4ae49e2b09a29503', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
