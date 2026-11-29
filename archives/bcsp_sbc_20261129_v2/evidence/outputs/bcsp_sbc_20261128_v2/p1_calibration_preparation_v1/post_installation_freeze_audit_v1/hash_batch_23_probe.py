import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__047__random_1_labels.npz', 'bytes': 76403, 'sha256': '5b96339b838ad81c7422cf7a947958a5cf1e161341f1a7ec736837ec48c1d8bf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__049__random_1_labels.npz', 'bytes': 78691, 'sha256': 'c1a9172f8240244ee47a1cc6308e52573ec448808f477c103a69f8ca96525baf', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__051__random_1_labels.npz', 'bytes': 77369, 'sha256': 'e595df65691287e3859e36bc23486b9afd2a30489ba225d703f363abd07389c0', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__053__random_1_labels.npz', 'bytes': 76915, 'sha256': '5a3223cb8d4e3766ea07beb9bde1144f13808f315781cb8578998cdcd7c2cc95', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__055__random_1_labels.npz', 'bytes': 78994, 'sha256': '343441b97eff23e086c82a449f5f02966efac595b49082bb7bf61d8d6e7d4c59', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__056__random_1_labels.npz', 'bytes': 77647, 'sha256': 'b5dfcc62b0c5921ebeca66a38fc366691b34591b6aecb8e165f579ed0ad729db', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__057__random_2_labels.npz', 'bytes': 77521, 'sha256': '1aae24daafc66c4abc32716ff3b8cee29a2b86274cf772789da1ee4440fed265', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__058__random_2_labels.npz', 'bytes': 75363, 'sha256': 'c6f531f47f46e4fb6ad3249a6d5e1b0411d8a17f87b471b6e0cbc76cefff613e', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
