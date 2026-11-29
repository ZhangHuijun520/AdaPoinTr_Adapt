import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__085__random_2.npz', 'bytes': 502532, 'sha256': '0fc3f6a605e9aee4a5fe717a186adce06bb33546dc2fda6b57f04bb9dbfa6998', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__089__bilateral.npz', 'bytes': 505527, 'sha256': '1b6bb94566f6753b59373252c9faf94e71ebbc0efce6be752dbb030f53e59499', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__089__frontoorbital.npz', 'bytes': 499521, 'sha256': '444fab038cc2ab5820581bd23eb1eea607337f68855391774c4e4e534abefb8a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__089__parietotemporal.npz', 'bytes': 502645, 'sha256': '9553978838fe9375d613117386c04dca0392c0ee19abfce0200a30b888d23a37', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__089__random_1.npz', 'bytes': 503539, 'sha256': '0d8a9a649549e9ebbd5cc798a9d5dc1c310e12853e1e5e0ba27db2f7d1ad79e3', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__089__random_2.npz', 'bytes': 504242, 'sha256': '2b9c88199b5c8fd623171ec2784652bf59481aad62526f7ae7d882565b245141', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__091__bilateral.npz', 'bytes': 504462, 'sha256': 'ba1d89e7403f07f9c6e156c6520da33c4a1ba9568c477c9305e48fa3f912a178', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__091__frontoorbital.npz', 'bytes': 500961, 'sha256': 'e9b0f8b454147a85ad718e4d33da4a04883b8bd745fc84d587ad44cb4d499816', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
