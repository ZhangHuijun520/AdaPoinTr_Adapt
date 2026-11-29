import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__081__random_1.npz', 'bytes': 505114, 'sha256': 'cf2591dfa630ae17ff42b069c24a006c699fa30c53e143f9a7a31dcd315c72a0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__081__random_2.npz', 'bytes': 503038, 'sha256': '07bbf087ecf5b9df078484e12fa38f54322967c71be2d9d71ee4a01db9162eb9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__082__bilateral.npz', 'bytes': 503439, 'sha256': 'e9bc2d5f5642fe3a58bd16c7141573ca04b8b74268acc3909e9d35a4702a329d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__082__frontoorbital.npz', 'bytes': 501220, 'sha256': '874a4c70a8b113daaeab94841c0e5b883a642292d38707bc10d9d9de7a564911', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__082__parietotemporal.npz', 'bytes': 502446, 'sha256': '27e0a28a15016745684ca1008bc979d60247051383bf79b346659ff1384c64dc', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__082__random_1.npz', 'bytes': 501970, 'sha256': '27fbc7747c7fe55b70a88ca81c2732dae2f14ab2d4264758234f896404646c80', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__082__random_2.npz', 'bytes': 504343, 'sha256': '976602fafd25268046a23790745b3b4e214458e83cf3e4f365c639e8a635af25', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__084__bilateral.npz', 'bytes': 503567, 'sha256': 'd718f171c2068da3efb9d6ed21e104685bc93c426800baab44f65ad62440cf84', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
