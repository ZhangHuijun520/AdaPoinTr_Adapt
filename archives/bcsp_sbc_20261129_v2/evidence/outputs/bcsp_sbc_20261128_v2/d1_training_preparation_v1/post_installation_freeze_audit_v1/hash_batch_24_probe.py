import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__parietotemporal_8192.npz', 'bytes': 157399, 'sha256': '97ca73bb315b803df6adb7ba213e509eb6a439c0216de60a6720af895b18416e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__random_1_8192.npz', 'bytes': 156106, 'sha256': 'd6024725da4f86133308f0af62c823da2eefce7a5a454503dcaccb77109a1281', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__066__random_2_8192.npz', 'bytes': 157888, 'sha256': '10b6e4a718d0ad7b200b2aaa6eb7b710d1dbf999a5f2c17d67f2031a9c02d4e5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__bilateral_8192.npz', 'bytes': 157634, 'sha256': '0a436425cd70861969d8ca42361d06fc184411a9b90ef540ea1f41a25cdf68af', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__frontoorbital_8192.npz', 'bytes': 156422, 'sha256': '559676fa9ab9a73a5aa2e97b691179a358dfb836ef0adbb17fd86e98c4c47510', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__parietotemporal_8192.npz', 'bytes': 157812, 'sha256': 'd5c0e3c611a81a608b464b85d7b2eabc19fd1e401849151b29c026d7c8031dc9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__random_1_8192.npz', 'bytes': 156376, 'sha256': '8af674dfc5bb2df66e61882c86fbb49d710720153c44dc4511e4d946bed88ea5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__random_2_8192.npz', 'bytes': 156132, 'sha256': '36f3a0f11d6ee300855e2fb2a8e2d40cbcae271f3738e7a2fed16c827ad9c196', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
