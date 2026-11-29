import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__067__random_2_8192.npz', 'bytes': 156132, 'sha256': '36f3a0f11d6ee300855e2fb2a8e2d40cbcae271f3738e7a2fed16c827ad9c196', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__071__random_2_8192.npz', 'bytes': 158053, 'sha256': 'd22a2229751a5229837360c136e0deacb4b80093d388d246835acf15a67556e3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/data/bcsp_geov1_foldd_8192_seed0_v1/points/train__072__random_2_8192.npz', 'bytes': 158068, 'sha256': 'e02966d055a9523065a1bf04baa5106d1950985982c4843e9261727524c02e2f', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/OASG_A_D_seed2026112102_a7jkrj_v1/ckpt-last.pth', 'bytes': 478859115, 'sha256': '90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/completion.json', 'bytes': 246794, 'sha256': '608aa72179e6cd3102cd4b992b64bd8f0954eb55374c9776c33bc48d0acdf821', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__000__bilateral.npz', 'bytes': 504864, 'sha256': '06a96832952ddb5c2ab3f43774538f9a83e7186471e70f866f494139b67708fa', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__001__bilateral.npz', 'bytes': 502863, 'sha256': '287c70d07817ef33b77e9f5b834f94cefdada2bab9e84e6a8888607c798c2e6b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v2/train__002__bilateral.npz', 'bytes': 505912, 'sha256': '78eb33449d9ac11a56ff0d3263790eff195ace21a161e1127f7d6b9936fa887f', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
