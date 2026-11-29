import os,socket
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
import json,stat,hashlib,base64,time
from pathlib import Path
root=Path('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P0b_pilot15_mt93wz_v1');assert root.is_dir() and root.resolve(strict=True)==root
todo=[root];files=[];dirs=[];total=0;nodes=0;start=time.monotonic()
while todo:
 p=todo.pop();nodes+=1;assert nodes<=2048 and time.monotonic()-start<15
 assert not any(x.is_symlink() for x in (p,*p.parents))
 s=p.lstat();assert s.st_uid==1000
 if stat.S_ISDIR(s.st_mode):dirs.append(str(p.relative_to(root)));todo.extend(p.iterdir())
 else:
  assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
  total+=s.st_size;assert total<=2147483648
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1048576),b''):h.update(b)
  files.append(dict(relative_path=str(p.relative_to(root)),bytes=s.st_size,sha256=h.hexdigest(),mtime_ns=s.st_mtime_ns))
p=root/'events.jsonl';assert p.stat().st_size<=1048576;b=p.read_bytes()
print(json.dumps(dict(files=sorted(files,key=lambda x:x['relative_path']),directories=sorted(dirs),total_bytes=total,events_base64=base64.b64encode(b).decode(),completion_exists=os.path.lexists(root/'completion.json'))))
