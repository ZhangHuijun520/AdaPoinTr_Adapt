import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__017__random_1.npz', 'bytes': 504410, 'sha256': 'a44fbe5336b8cbecadef901db9123857b32af747462b11eaaa8f234142260953', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__017__random_2.npz', 'bytes': 503295, 'sha256': '4e9d3279ba9179fdac4591902f99da6ebd539a2045301db5fbe09c30933e11e6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__018__bilateral.npz', 'bytes': 504376, 'sha256': '66789786a2f9cb7e89ff54cfb325cf67af918e6b8761f1682e9025adda2f9903', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__018__frontoorbital.npz', 'bytes': 501836, 'sha256': '58550d03786c11c241576e5c1401632ed5dc5facc464d39c40ff135a01343977', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__018__parietotemporal.npz', 'bytes': 503515, 'sha256': '0c63daf2ce5612265e21e33b2be032734f330b43affa388fe5c82b95c8f8a226', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__018__random_2.npz', 'bytes': 503274, 'sha256': '64778b537c4027b55a58c87855fc5bb1a4fcb96046e109180336446414062efe', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__019__bilateral.npz', 'bytes': 504379, 'sha256': 'cab358864a6d6d3627355f28f09b4774ebb0892c9ee4c383c14cd5906ab05913', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__019__frontoorbital.npz', 'bytes': 500732, 'sha256': '0c6b7d3710286ec451fd05ab183b176466613199754deebd077d46b08da76001', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
