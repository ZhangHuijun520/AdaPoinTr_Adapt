import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__000__random_1.npz', 'bytes': 503733, 'sha256': '07662666fdbc07ae6009417f46c7f9f904e5445009e76c2a60cf2b598c452796', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__000__random_2.npz', 'bytes': 504812, 'sha256': 'd9dc702e62021d6540dcab4905fa070de801564e90abeb2d8d6cfa8d1a4b3c1b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__001__frontoorbital.npz', 'bytes': 502705, 'sha256': 'f2368cc191c80b1ac8d46816d14f7fad2dc08e005abdd63b3c308b751035dd31', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__001__parietotemporal.npz', 'bytes': 504275, 'sha256': 'fd9e9436f9d7980fca56eb56fd7318308be13075a8cbf89bcbcb9ae7c48981c0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__001__random_1.npz', 'bytes': 504049, 'sha256': 'e1bca977f4d571c9e3987a241253c7821ee6874998fafb0d2b82e4b2facdb933', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__001__random_2.npz', 'bytes': 504720, 'sha256': '5f4f4cfce306d363cd2591a2c875b74e9c455bec43ffa31de99df815dac84a1d', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__002__frontoorbital.npz', 'bytes': 501789, 'sha256': '4408d0cacbb0e03548a151493135996b899dd855e2c6bec199c33069130161b9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__002__parietotemporal.npz', 'bytes': 502589, 'sha256': '95e6756c4cba0f8f20ece3e194b40ad13bee74048d400adce7fa61a247175297', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
