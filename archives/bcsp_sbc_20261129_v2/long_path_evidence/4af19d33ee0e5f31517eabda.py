import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
rows=[{'path': '/home/jovyan/SBC_P0b_constructor_request_mt93wz_supplement_v2.tar.gz', 'bytes': 12206, 'sha256': 'c460a548eac7d991cc7195468a02f64c4175789df13398584f3f7f09914e34e1', 'kind': 'upload'}, {'path': '/home/jovyan/SBC_P0b_constructor_request_mt93wz_supplement_v2.tar.gz.sha256', 'bytes': 122, 'sha256': '19a26204622ee1dc3ef15b49fb7a64a798fd28e9a2a7d45434ee114706b31860', 'kind': 'checksum'}, {'path': '/home/jovyan/SBC_P0b_constructor_request_mt93wz_supplement_v2.tar.gz.size', 'bytes': 6, 'sha256': '0cb33833ebf2ddee26e70bb6f9d176c9004d0a9678b38b60a32a876fe7a0ceca', 'kind': 'checksum'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v1/events.jsonl', 'bytes': 4361, 'sha256': 'fa51b26e09bd47ade676a040bef2cd788ecbf074b021afc88b9d38fcf38891c2', 'kind': 'preserved_failure'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/SBC_P0b_pilot15_execution_request_mt93wz_v1.json', 'bytes': 37509, 'sha256': '69174bf793e0cd6ef1891233c0b18cdbf430eff9de6b799d1bd0601afc9f613f', 'kind': 'preserved_failure'}];out=[]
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
