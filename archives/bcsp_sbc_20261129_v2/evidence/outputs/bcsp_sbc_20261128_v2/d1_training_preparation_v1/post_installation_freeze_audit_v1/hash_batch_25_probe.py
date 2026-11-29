import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__071__bilateral_8192.npz', 'bytes': 156582, 'sha256': 'ad1c23ead4fc088344131550eb8352f0da7b21c8d7b6113db1793a060e30da40', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__071__frontoorbital_8192.npz', 'bytes': 155524, 'sha256': '565188c78906831eaa65873e3b5f70732b0c52cd64770095543e680fd4d58208', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__071__parietotemporal_8192.npz', 'bytes': 158241, 'sha256': '846f6e17db75a32adb813e4b8fa1f6b9eec68b82a8383df737ec8650701025d6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__071__random_1_8192.npz', 'bytes': 157421, 'sha256': '279a4db27edf7f2532a95544bac38d24b4b93647b15b04c9a83285ad6ed161be', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__071__random_2_8192.npz', 'bytes': 158053, 'sha256': 'd22a2229751a5229837360c136e0deacb4b80093d388d246835acf15a67556e3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__bilateral_8192.npz', 'bytes': 158006, 'sha256': '99a9abc763da8514e8e3092d853838898e2f70ddd6c9004f51b6ef6cc6564cf7', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__frontoorbital_8192.npz', 'bytes': 156347, 'sha256': '7b62dc4e80c5c63fd19b410c5f454e4f29c86587e3b960adb243e47eb90753d0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__parietotemporal_8192.npz', 'bytes': 157250, 'sha256': 'b7f22d6c69b72cf2766e16c952dc63343cab00ce1f76e5cda8e4d0fdd28a7e29', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
