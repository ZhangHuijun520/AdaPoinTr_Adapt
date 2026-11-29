import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__random_1_8192.npz', 'bytes': 156482, 'sha256': '2fb80c19b6cec328edd753b7258f581fba946fa7df2821849c38427287491f46', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__013__random_2_8192.npz', 'bytes': 156083, 'sha256': 'd3dbdfafdf1c272b55efe2b98e43bcc2cc3ea75f1133e0fcf6408af5c0c07d0c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__bilateral_8192.npz', 'bytes': 158225, 'sha256': 'cbd80279a430ad13502c4f2d29e786de6b499b8a82a57352de41150e779ad9ce', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__frontoorbital_8192.npz', 'bytes': 156379, 'sha256': 'a25a69f9fbd84a5f84d1d39227a6dc09dcfcc923dd4a956d4a2ee924a3f70e36', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__parietotemporal_8192.npz', 'bytes': 157403, 'sha256': 'c179af90f57040bac6222703f2a0e7d82826a4ea21840526982e0a2fb8afbc38', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__random_1_8192.npz', 'bytes': 156429, 'sha256': 'a086c389a7207e17061012fb514c2b5f8cb0eea290ff35d17bb0832ca7926cfe', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__017__random_2_8192.npz', 'bytes': 157491, 'sha256': 'b101d061f8048e73b838524440452c5e65b9aacaf3449832c1057e9de3f79bbf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__018__bilateral_8192.npz', 'bytes': 157308, 'sha256': '6de2a8526145c1f5ea96eb61385fcdced6cfbfa10ac04761e5af2b69addd187e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
