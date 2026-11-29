import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__084__frontoorbital.npz', 'bytes': 501360, 'sha256': 'f6fff38873c16db3ef1d5f19fce7e58b61988446e9856a57413f464baf437f2d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__084__parietotemporal.npz', 'bytes': 503707, 'sha256': '042a0d82bbc45ca2af05e406e060bd9c5cad7090d0f79d728cfddd66ed22d896', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__084__random_1.npz', 'bytes': 504766, 'sha256': 'bef86103e469711acbf9e17e75da50ef155f73115e270f52acf7ae850abd9525', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__084__random_2.npz', 'bytes': 504790, 'sha256': '389003fdd84b3d07e2f1dcf326aa21a0eaa4bcd823ba33b4ab1aa440bfe8184c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__085__bilateral.npz', 'bytes': 503386, 'sha256': '6a5fac3603c931cefdd3230d756ac2ca8b97e521c378a28e590a57dc0887e50c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__085__frontoorbital.npz', 'bytes': 500493, 'sha256': '572fad1714d6240b1eceafa333b594edbaf54ebff7e0f0bd1dea7dc5726e3923', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__085__parietotemporal.npz', 'bytes': 500420, 'sha256': '17f1c1b14caa6803553d9b0d9155177e19fabe2cf8e79eeb575cf0762210b0db', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__085__random_1.npz', 'bytes': 505210, 'sha256': 'ce6797affdfa7c11665de8dc6662d7b59ee65900b1d18e21aa2cf57de7629343', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
