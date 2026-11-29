import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__parietotemporal_labels.npz', 'bytes': 74873, 'sha256': '2375a1e3241bef50108618dfd43406c9b95907911c54117504d1150a2c5bc6ca', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__random_1_labels.npz', 'bytes': 78691, 'sha256': 'c1a9172f8240244ee47a1cc6308e52573ec448808f477c103a69f8ca96525baf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__random_2_labels.npz', 'bytes': 76510, 'sha256': '7d200af4bc94230aad0f908010a370c044b99ea851aa40bf50c09ded7f526081', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__bilateral_labels.npz', 'bytes': 78661, 'sha256': '1fcdd596f71a70e1d483b01458046086b8ad887383297ac5625a8330e32f2698', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__frontoorbital_labels.npz', 'bytes': 69325, 'sha256': '7129a531ca9955c305027d0265d48aaeed074af1229d6d97b1af59a8d5ed050b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__parietotemporal_labels.npz', 'bytes': 73334, 'sha256': '64c00075f5a8d4918539fb3656bed83b1e49196e1846d5de4a50cc31c9db6f27', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__random_1_labels.npz', 'bytes': 77369, 'sha256': 'e595df65691287e3859e36bc23486b9afd2a30489ba225d703f363abd07389c0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__random_2_labels.npz', 'bytes': 76660, 'sha256': '2af2252470d0f946f28bc48018f8e65a13c57059ee59ac30d6ee58fab726fd59', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
