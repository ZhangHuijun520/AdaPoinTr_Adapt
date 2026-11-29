import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__frontoorbital_8192.npz', 'bytes': 156660, 'sha256': '179a54d3cc941ed03b5de7b1f12b5e59e05e42f89619253e413315a1665141c4', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__parietotemporal_8192.npz', 'bytes': 157321, 'sha256': '0d6350abea8de7c40f3841708d81d584549c28b8152dc052ceb6cf8b8814cf15', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__random_1_8192.npz', 'bytes': 157859, 'sha256': 'dee139ed533590073481ddc132e02e9ae96b6d950549ae1af45f8d4c9c9fe83a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__001__random_2_8192.npz', 'bytes': 157822, 'sha256': '69cea99523b3cfb5d62413674eaa6c5c8b8ad0ab601931a6a537726b66ff4e31', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__bilateral_8192.npz', 'bytes': 158217, 'sha256': 'bc620999c2f1edadf80ec03431a4dd8e85b162818d96f835f1c9544a2d16f6b0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__frontoorbital_8192.npz', 'bytes': 155959, 'sha256': '4af9a40dde485d2867f14708af00713e312fbc0dfd61a23d466b52d4e1778dd7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__parietotemporal_8192.npz', 'bytes': 157001, 'sha256': 'd72ea9a5d2bd47b6c692fa11bd5841abd93f6b712cc519f17331ab569b1744ab', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__002__random_1_8192.npz', 'bytes': 157511, 'sha256': '8ca212ef49f38380101f5590d9b3c9b881c1ccfa5ee1359c8211ac39847d5dd9', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
