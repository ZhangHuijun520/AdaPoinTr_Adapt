import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,time
from pathlib import Path
needle='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p0b_20261128_v1/sbc_pilot15_entry_v1.py'.encode();hits=[];denied=0;raced=0;scanned=0;total=0;start=time.monotonic()
paths=list(Path('/proc').iterdir());assert len(paths)<8192
for p in paths:
 if not p.name.isdigit() or int(p.name)==os.getpid():continue
 assert time.monotonic()-start<10;scanned+=1
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(65537)
  assert len(b)<=65536;total+=len(b);assert total<=8388608
  if needle in b:hits.append(dict(pid=int(p.name),status=[x for x in (p/'status').read_text().splitlines() if x.startswith(('Name:','State:','PPid:','Uid:'))]))
 except PermissionError:denied+=1
 except (FileNotFoundError,ProcessLookupError):raced+=1
print(json.dumps(dict(scope='current container visible procfs',hits=hits,denied=denied,raced=raced,scanned=scanned)))
