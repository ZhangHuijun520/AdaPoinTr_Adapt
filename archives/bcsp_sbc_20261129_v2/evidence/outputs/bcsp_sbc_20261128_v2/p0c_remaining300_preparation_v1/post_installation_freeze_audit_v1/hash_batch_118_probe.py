import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__080__random_2_8192.npz', 'bytes': 157157, 'sha256': 'dbef49f275af326946108c2f66f9eacf06c26cc306c2a001a043dd6c7197438b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__bilateral_8192.npz', 'bytes': 157376, 'sha256': '1c9754cb43898ab0bd002bf2a1fd41bc8bea5ecaa51664c2d66b6a49ef708e51', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__frontoorbital_8192.npz', 'bytes': 155801, 'sha256': '075b5dcfa1ec00f6009f7e7b7298ecbb7e373e3f02321c2a2a60edce1f0bdf78', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__parietotemporal_8192.npz', 'bytes': 157159, 'sha256': '30cd5c4f225ee2d1bb1668d2058dabde8bb0f5c12680163df3aa69eae8f8abec', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__081__random_1_8192.npz', 'bytes': 158042, 'sha256': 'cf0099d10f27672ba596bcece81b8d7bba3febe165646410ee93fe443063cb5a', 'kind': 'reused'}];out=[]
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
