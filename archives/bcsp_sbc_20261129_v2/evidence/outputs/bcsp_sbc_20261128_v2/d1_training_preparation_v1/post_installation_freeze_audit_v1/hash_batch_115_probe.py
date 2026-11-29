import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__frontoorbital_labels.npz', 'bytes': 70748, 'sha256': '17c3bd9599cb5aa9a0943dcdf4c848ce3616f98fb2af45e4adf5367e30d5f197', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__parietotemporal_labels.npz', 'bytes': 76321, 'sha256': 'dcdbed034817cbc180fa1783efec4bcd648c39393ccbc7876e493e3f670f3f2a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__random_1_labels.npz', 'bytes': 77304, 'sha256': '436093e0346844045b2a21b0e464a5e95eae56fb9adea4ae9e3dd9888644e395', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__084__random_2_labels.npz', 'bytes': 77358, 'sha256': 'f65f9bdb811e19c6fcb0076336065729cd2782363a2657419a3caed23bf8e8af', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__085__bilateral_labels.npz', 'bytes': 76743, 'sha256': 'a2598507995d82b243a79dee3401649c481edffc0e098927c8c97eff246b0701', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__085__frontoorbital_labels.npz', 'bytes': 70885, 'sha256': '5226fcac8820402233a14575f28ecc120dab72bfbd85a6e6c1a4ca50aa5bc3c9', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__085__parietotemporal_labels.npz', 'bytes': 73500, 'sha256': '397b34ee45e4dd392da26c293ec5befc80d447e203a10ac9d00385152628e8aa', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__085__random_1_labels.npz', 'bytes': 78198, 'sha256': '32d5bb89d96e5c3747251382a76380267a0b5f99d0325ef88424b85dc5aa1e9f', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
