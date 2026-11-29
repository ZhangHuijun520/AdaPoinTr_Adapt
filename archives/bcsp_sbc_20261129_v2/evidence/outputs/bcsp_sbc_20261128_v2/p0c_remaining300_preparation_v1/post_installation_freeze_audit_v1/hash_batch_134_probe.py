import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__112__random_2_8192.npz', 'bytes': 156617, 'sha256': '8a167c4aaaebb9f02b528382190f5b89894828f13f193a970ce60b01d7a61084', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__113__bilateral_8192.npz', 'bytes': 158592, 'sha256': '3b44445dd38594a4be29243a6af8fd3112aee5e6404748a21e49e208fc6397f4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__113__frontoorbital_8192.npz', 'bytes': 156944, 'sha256': '3a37b8ccdcab436b999b6a723159fbacc080ad14f139c937e5243dea34659773', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__113__parietotemporal_8192.npz', 'bytes': 157637, 'sha256': 'd92ab80aeabfbe364fad4245175e94b9f9325814ea787165da2b40920f0c3376', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__113__random_1_8192.npz', 'bytes': 156373, 'sha256': 'a5be0dc91d1140d669444060d75182ddc04000ac4e18e1fe2ceeb70fdf4adc45', 'kind': 'reused'}];out=[]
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
