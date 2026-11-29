import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__random_1_labels.npz', 'bytes': 78994, 'sha256': '343441b97eff23e086c82a449f5f02966efac595b49082bb7bf61d8d6e7d4c59', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__random_2_labels.npz', 'bytes': 76518, 'sha256': 'dfb04c5b66313c9e9defedb500106795466cd609522cb2f1665f008fbde4c6ea', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__bilateral_labels.npz', 'bytes': 78063, 'sha256': '178d4ad06c0eed20a50c1ee1eb65750939777c3d5ea372e995bee242440e9388', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__frontoorbital_labels.npz', 'bytes': 73243, 'sha256': '55b3b5e7cf3bcd1a1e6a5fadef8a3342f44f27f277d35133f863dfe69e5abacb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__parietotemporal_labels.npz', 'bytes': 72626, 'sha256': '59b55bbb597233cbd4032d08a67f7be22f11c7697ff039be0428eeff2019f7e0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__random_1_labels.npz', 'bytes': 77647, 'sha256': 'b5dfcc62b0c5921ebeca66a38fc366691b34591b6aecb8e165f579ed0ad729db', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__random_2_labels.npz', 'bytes': 76803, 'sha256': 'aed1e54bf54021b491909a31ab401c4f0b4e0e74266bb47e4f1dd08503f26f47', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__bilateral_labels.npz', 'bytes': 75694, 'sha256': '2160acd5cb9ca6139647ed86a873c55ef6e0b8a1664d34a4f41c1d023a8cc4e5', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
