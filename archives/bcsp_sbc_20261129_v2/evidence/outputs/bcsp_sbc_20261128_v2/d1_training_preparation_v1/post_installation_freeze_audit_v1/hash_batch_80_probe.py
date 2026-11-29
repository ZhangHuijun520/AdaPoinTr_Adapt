import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
out=[]
for r in [{'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__113__random_1.npz', 'bytes': 502359, 'sha256': '1d3b44508bd2fa0b16c139cb1961e359ac0b5835bf35b90e439becd464fe2adb', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0c_remaining300_mt93wz_v1/train__113__random_2.npz', 'bytes': 504306, 'sha256': '3883d9213dd87c6be95617fb555f2fddfe31eb62b55a14db27c30cd883eacb8b', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P1_calibration_mt93wz_v1/events.jsonl', 'bytes': 33304, 'sha256': '62a53f7559442ec5e54fdea2dd9c6bfbb0a1abc6be494c6ca88d44b626afcac8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P1_calibration_mt93wz_v1/failure.json', 'bytes': 1316, 'sha256': '0ba0a91ced2fbfabb739b2a5e0bf68768603a21aebe2ab36ded5ebb1d5fc6ad1', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P1_pcap_continuation_mt93wz_v1/completion.json', 'bytes': 213501, 'sha256': '5a8f58bc2e4c53d42891b75de904c841bcbef7d7bbaf049a45f269720eebcdc8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P1_pcap_continuation_mt93wz_v1/events.jsonl', 'bytes': 223505, 'sha256': '6b822777349ba715efa51abe326331e00089b86656c7de3a50cec2db7ebdf200', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_f0_cuda_20261110_v1/bcsp_mamba_encoder_v1.py', 'bytes': 3546, 'sha256': '5c5d32ccaead239ca4db542a8041f0f81ac1596e8f5c6519788a879642111bd8', 'kind': 'reused'}, {'path': '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_f0_cuda_20261110_v1/bcsp_p1_model_factory_v1.py', 'bytes': 4396, 'sha256': '59ce47093ce97c217dfe46d7075e460e798fe552adaeec54740c75d84ce405e4', 'kind': 'reused'}]:
 p=Path(r['path']);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_size==r['bytes'],str(p)
 if r['kind']=='installed':assert s.st_uid==1000 and s.st_nlink==1
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert h.hexdigest()==r['sha256'],str(p)
 out.append(dict(r,actual_sha256=h.hexdigest(),uid=s.st_uid,nlink=s.st_nlink,mode=stat.S_IMODE(s.st_mode)))
print(json.dumps(out))
