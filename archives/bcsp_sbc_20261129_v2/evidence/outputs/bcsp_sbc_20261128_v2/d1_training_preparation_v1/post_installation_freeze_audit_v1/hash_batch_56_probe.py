import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__042__frontoorbital.npz', 'bytes': 500078, 'sha256': '33ddcaf36c25d8f4b586075dc8151d8c6b7c62d12afd0d9fc5d915ce2fdfa42b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__042__parietotemporal.npz', 'bytes': 502756, 'sha256': 'ad2c46d3c86d397b8c2357aa2ba4b90a990b0d5d8baf97ed3b1b0499d3f26134', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__042__random_1.npz', 'bytes': 504885, 'sha256': '5d7f4aba59a2e37d5795cebf97b27abb4128280ae3d50568418dae09da6b9397', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__042__random_2.npz', 'bytes': 503770, 'sha256': 'b5823d4ecb565dece30261fd819c2c08533f26c6e6b714d03438a7139b3fe3dd', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__045__bilateral.npz', 'bytes': 505627, 'sha256': '860ccce0ef1a9c72a94885de818232f7ca93c872fa090ed02f82fa461ed6bb4a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__045__frontoorbital.npz', 'bytes': 501224, 'sha256': 'fe5514414496209b9acfcbe8481b643c5a6861942ef1a857ce427f22d11e52a9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__045__parietotemporal.npz', 'bytes': 504386, 'sha256': '641821c70ab574f9b03f35a5e7d59ba6e9bd2add2bcfa3c3a659a37bdec307d3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__045__random_1.npz', 'bytes': 505012, 'sha256': 'e259a9bb25107c055718ff72599910b65b433bf7b77118a55f5b4669d929da41', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
