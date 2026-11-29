import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__bilateral_8192.npz', 'bytes': 157376, 'sha256': '1c9754cb43898ab0bd002bf2a1fd41bc8bea5ecaa51664c2d66b6a49ef708e51', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__frontoorbital_8192.npz', 'bytes': 155801, 'sha256': '075b5dcfa1ec00f6009f7e7b7298ecbb7e373e3f02321c2a2a60edce1f0bdf78', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__parietotemporal_8192.npz', 'bytes': 157159, 'sha256': '30cd5c4f225ee2d1bb1668d2058dabde8bb0f5c12680163df3aa69eae8f8abec', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__random_1_8192.npz', 'bytes': 158042, 'sha256': 'cf0099d10f27672ba596bcece81b8d7bba3febe165646410ee93fe443063cb5a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__random_2_8192.npz', 'bytes': 156932, 'sha256': '81d3e51b8e653ab00916265bb048084fb76885609643a76e1caefaed33cb33df', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__bilateral_8192.npz', 'bytes': 155912, 'sha256': '367aa2ec63d598393c97b4ac0d5ce63f29484e542566da1061b73371b52f8f86', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__frontoorbital_8192.npz', 'bytes': 156029, 'sha256': '8adeb574caaad40b8353dab9a6058c070fe9d77bdc7af6930e8f5aea7475e4b7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__082__parietotemporal_8192.npz', 'bytes': 156320, 'sha256': 'db63903afcec49e81441cfea3b896d34eeb649789c8fb6f31e29f00c92a08ab2', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
