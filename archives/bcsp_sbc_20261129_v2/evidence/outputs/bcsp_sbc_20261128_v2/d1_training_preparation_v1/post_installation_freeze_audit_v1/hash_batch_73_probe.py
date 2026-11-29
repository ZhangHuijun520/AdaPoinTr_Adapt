import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__091__parietotemporal.npz', 'bytes': 502710, 'sha256': '0a0cc5eef731ffd578af760ccbbb89b7c018d1f476556be962b214b6491f5f1c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__091__random_1.npz', 'bytes': 504462, 'sha256': '1df61a40567f81cec57cb13cb1459b652ddcba30dc587ceea4cadd3d1f89315d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__091__random_2.npz', 'bytes': 502381, 'sha256': 'e0755b572429b23cb3ae3508306d85c40cb8bd01991a8524c17a898dd67934a5', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__092__bilateral.npz', 'bytes': 505376, 'sha256': '5edd0eef821f8aab89f178765e824a13def72c73c87ea6e41dca3d71f70bf68e', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__092__frontoorbital.npz', 'bytes': 502414, 'sha256': 'def84388e5318da470fb01cb2fdac6ba60bb491d77cf23949a1559b58438e459', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__092__parietotemporal.npz', 'bytes': 503356, 'sha256': '12afe753b1b673c177018b932498a2b3e4d4dc43905ba782e509e3bbee24cb02', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__092__random_1.npz', 'bytes': 501882, 'sha256': '7abfd55d65eb33cb6ad88e19ccd7bb95fd79ddeff02547456ebb45905f03722a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__092__random_2.npz', 'bytes': 505026, 'sha256': '2793bdd7bb3d70a866e9a68169b781c7d4c9aea58b04824736ce597b566e4047', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
