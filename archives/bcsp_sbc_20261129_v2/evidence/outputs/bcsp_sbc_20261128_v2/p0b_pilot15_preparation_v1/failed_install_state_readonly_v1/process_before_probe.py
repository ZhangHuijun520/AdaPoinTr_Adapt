import socket,os
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,time
from pathlib import Path
start=time.monotonic();hits=[];denied=0;raced=0;scanned=0;total=0
paths=list(Path('/proc').iterdir());assert len(paths)<8192
for p in paths:
 if not p.name.isdigit() or int(p.name)==os.getpid():continue
 assert time.monotonic()-start<10
 scanned+=1
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(65537)
  assert len(b)<=65536;total+=len(b);assert total<8388608
  if 'eNq9WFlv20gSfjfg/6A3kjFDkSIlinK4QCbwAMF64iAxJrMQBKLJ7rZ7zCtsUpGSyX/fqm6SOuDNzC4G+5Co2Ufd9VWVRVFXTTuppC338K/Knlhr/y6r0n4k8jEXqd2S'.encode() in b:
   status=(p/'status').read_text()
   hits.append(dict(pid=int(p.name),status_lines=[l for l in status.splitlines() if l.startswith(('Name:','State:','Uid:','PPid:'))]))
 except PermissionError:denied+=1
 except (FileNotFoundError,ProcessLookupError):raced+=1
print(json.dumps(dict(hostname=socket.gethostname(),scope='current container visible procfs only',exact_install_payload_matches=hits,scanned=scanned,denied=denied,raced=raced,cmdline_bytes=total,seconds=time.monotonic()-start)))
