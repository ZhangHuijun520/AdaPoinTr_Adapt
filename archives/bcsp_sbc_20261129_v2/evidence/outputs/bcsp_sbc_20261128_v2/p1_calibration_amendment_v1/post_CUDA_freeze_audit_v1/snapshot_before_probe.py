import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,hashlib,stat
from pathlib import Path
root=Path('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P1_pcap_continuation_mt93wz_v1');install=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1')
def clean(p):
 assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents))
 return p
files=[];dirs=[];total=0
for p in [root,*root.rglob('*')]:
 clean(p);s=p.lstat();assert s.st_uid==1000
 if stat.S_ISDIR(s.st_mode):dirs.append(dict(path=str(p.relative_to(root)),mtime_ns=s.st_mtime_ns))
 else:
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and len(files)<200 and s.st_size<=16777216
  total+=s.st_size;assert total<=67108864
  files.append(dict(path=str(p.relative_to(root)),bytes=s.st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),mtime_ns=s.st_mtime_ns))
clean(install);entries=list(install.iterdir());assert sorted(p.name for p in entries)==['P1_amendment_call_budget_v1.json', 'SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json', 'authorization_v1.json', 'bcsp_sbc_loss_pcap_v2.py', 'frozen_calibration_reuse_v1.json', 'runtime_v1.json', 'sbc_p1_continuation_core_v1.py', 'sbc_p1_continuation_entry_v1.py']
for p in entries:
 s=clean(p).lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_nlink==1
live=[]
for p in Path('/proc').iterdir():
 if not p.name.isdigit():continue
 try:b=(p/'cmdline').read_bytes().split(bytes([0]))
 except (FileNotFoundError,PermissionError,ProcessLookupError):continue
 if any(x.decode('utf-8','replace') in ['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1/sbc_p1_continuation_entry_v1.py', '/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_20261128_v1/sbc_p1_launcher_v1.py'] for x in b):live.append(int(p.name))
assert not live
print(json.dumps(dict(files=sorted(files,key=lambda x:x['path']),directories=sorted(dirs,key=lambda x:x['path']),total_bytes=total,live_worker_pids=live,install_files=sorted(str(p) for p in entries))))
