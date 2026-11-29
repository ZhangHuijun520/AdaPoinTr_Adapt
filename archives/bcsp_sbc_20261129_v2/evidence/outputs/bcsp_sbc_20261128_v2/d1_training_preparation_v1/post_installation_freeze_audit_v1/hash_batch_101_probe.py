import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__045__random_2_labels.npz', 'bytes': 77331, 'sha256': 'f05ce4de42efe00e63a89602991ff40ce972fadc8cbdf76d29e70db6c2b83754', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__bilateral_labels.npz', 'bytes': 74678, 'sha256': '6f23b1f9505f7a1152adc0dbb939a75a57e082e2850b50f51abeb05bfdf4986c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__frontoorbital_labels.npz', 'bytes': 71448, 'sha256': '0c8175a3f2946d530b5541c05222aaa02f193b7736714938d9e6bfc83158cad0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__parietotemporal_labels.npz', 'bytes': 72393, 'sha256': '35051c44ebb144f014e490748dc8e844102925579969a80ef828b59ce1a0c454', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__random_1_labels.npz', 'bytes': 76403, 'sha256': '5b96339b838ad81c7422cf7a947958a5cf1e161341f1a7ec736837ec48c1d8bf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__random_2_labels.npz', 'bytes': 76261, 'sha256': '86c118ed423efe143880bc8b0a32a75239736bfdcb50ba9702f9346133e86f11', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__bilateral_labels.npz', 'bytes': 76822, 'sha256': '7da66ee90c2daa32a57d444d52c8c0f2e9eb681d8eb972b5de7b33b484828d04', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__frontoorbital_labels.npz', 'bytes': 73791, 'sha256': 'fcbe6848e4395baa639d274d19e981bbf86ea36f7c1a187a82f135862dcc38b4', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
