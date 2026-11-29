import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__parietotemporal_labels.npz', 'bytes': 74295, 'sha256': '92fdbc3ca4a9de3996066b5a1bd840784acaa3a22f6085154a69fdcb713907d6', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__023__random_1_labels.npz', 'bytes': 76992, 'sha256': '941cfdb7d2070675c37a8dd26ab3240ae809262e67775d5b747f892d2835072b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__024__bilateral_labels.npz', 'bytes': 73231, 'sha256': 'e2e357872f7d3424585608954890699e01d965095f751b49c261bd6adb9df65a', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__024__frontoorbital_labels.npz', 'bytes': 69004, 'sha256': 'ae23a806d6d54ae4415468638143cec24f73f7e1ebe0fbefae724a27fcf03554', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__024__parietotemporal_labels.npz', 'bytes': 75842, 'sha256': '72a7fa74ad3aaa739031887eb3d5282989011d81d4104b737e45adcddbf1375c', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__024__random_1_labels.npz', 'bytes': 77372, 'sha256': 'c6c866d2d7a9d9ec00573fa36e76fd3d3226b02c8ba022eb4bc8a35d437c5f79', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__025__bilateral_labels.npz', 'bytes': 76643, 'sha256': 'cb627df85240bff4ae573dc7c1308439443d167e2331e8689b6746d77f37df77', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0c300_20261128_v1/labels/train__025__frontoorbital_labels.npz', 'bytes': 72252, 'sha256': 'e5d15d0ff8021653cbba12484fc7a0527c91b414b045b5d78a5b3ae9c12bfc1f', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
