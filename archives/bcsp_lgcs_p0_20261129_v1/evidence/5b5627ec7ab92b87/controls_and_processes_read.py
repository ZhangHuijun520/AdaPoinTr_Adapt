import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
q=json.loads(b)
paths=[q['controls'][k] for k in ('authorization','runtime')]
rows=[]
for name in paths:
 p=Path(name);assert p.resolve()==p and not any(x.is_symlink() for x in (p,*p.parents));b=p.read_bytes();assert len(b)<262144
 rows.append(dict(path=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
entries=[p for p in Path('/proc').iterdir() if p.name.isdigit()];assert len(entries)<=8192
matches=[];unreadable=[]
for p in entries:
 if int(p.name)==os.getpid():continue
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(16385)
  assert len(b)<=16384
  if any(x in b for x in (b'lgcs_pilot2_entry_v1.py',b'lgcs_pilot2_launcher_v1.py')):matches.append(int(p.name))
 except FileNotFoundError:pass
 except PermissionError:unreadable.append(int(p.name))
print(json.dumps(dict(controls=rows,matching_processes=matches,unreadable_pids=unreadable,processes_seen=len(entries))))
