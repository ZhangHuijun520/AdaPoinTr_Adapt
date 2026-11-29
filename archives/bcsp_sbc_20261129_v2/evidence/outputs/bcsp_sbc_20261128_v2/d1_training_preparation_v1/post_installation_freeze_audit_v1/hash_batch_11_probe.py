import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__random_1_8192.npz', 'bytes': 156826, 'sha256': 'a5d02d6dded321b14bf762dbf375c5f12d0a661fbf8233e7c21e3878e205d94f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__026__random_2_8192.npz', 'bytes': 156671, 'sha256': '3add298f19025bf64791585ac1060bb9ec92ac7bee3c4c51c5e6b0102fb50c6b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__028__bilateral_8192.npz', 'bytes': 157737, 'sha256': 'ef5c2f70fd6b88ac976d1248559ba4a7493b83821390472c82fe6fc2cb1c4251', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__028__frontoorbital_8192.npz', 'bytes': 156585, 'sha256': '164cf5fe4000b307560307d76dae09edddd2e30fcdf98c64a59a006b5e508cb9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__028__parietotemporal_8192.npz', 'bytes': 157043, 'sha256': '7e32a3d2e4298e480969b4d41189fbd9b3a999ba07931208cc06dc910e915eb3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__028__random_1_8192.npz', 'bytes': 158297, 'sha256': 'ab0d4e9d4074fa7ec6329e35a807213f1bf05002a32031dec2f5e2465cfb7877', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__028__random_2_8192.npz', 'bytes': 157454, 'sha256': 'dbce9443e78471280c7357d1359b4d38f9c4f0415723fdb78b5ecd374250c874', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__031__bilateral_8192.npz', 'bytes': 158151, 'sha256': '0172aed7b4fd2ae5fc34792f83bf089ab9cd5a789dedb0b364da384c368eb222', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
