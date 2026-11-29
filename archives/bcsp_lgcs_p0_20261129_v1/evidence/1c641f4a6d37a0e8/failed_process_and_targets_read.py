import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat,time
root='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1'
paths=['<R>', '<R>/raw', '<R>/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json', '<R>/lgcs_d_replay_v1.py', '<R>/lgcs_native_observer_v1.py', '<R>/lgcs_pilot2_entry_v1.py', '<R>/lgcs_pilot2_launcher_v1.py', '<R>/lgcs_point_kernels_v1.py', '<R>/lgcs_reference_v1.py', '<R>/raw/train__025__frontoorbital_D.nrrd', '<R>/raw/train__025__frontoorbital_G.nrrd', '<R>/raw/train__031__bilateral_D.nrrd', '<R>/raw/train__031__bilateral_G.nrrd', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1', '/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_launch_v1', '<R>/authorization.json', '<R>/runtime.json']
rows=[]
for name in paths:
 p=Path(name.replace('<R>',root));exists=os.path.lexists(p)
 row=dict(path=str(p),exists=exists)
 if exists:
  a=p.lstat();row.update(mode=a.st_mode,bytes=a.st_size,is_dir=stat.S_ISDIR(a.st_mode),is_regular=stat.S_ISREG(a.st_mode),symlink=stat.S_ISLNK(a.st_mode))
 rows.append(row)
entries=sorted((p for p in Path('/proc').iterdir() if p.name.isdigit()),key=lambda p:int(p.name))
assert len(entries)<=8192
matches=[];unreadable=[]
for p in entries:
 pid=int(p.name)
 if pid==os.getpid():continue
 try:
  with (p/'cmdline').open('rb') as f:b=f.read(16385)
  assert len(b)<=16384
  args=b.split(b'\0');exact=any(hashlib.sha256(x).hexdigest()=='b91f66f8fb96cf31e75f3882e326554c097c40100320712333e7dcff78a8248b' for x in args)
  worker=any(b'lgcs_pilot2_entry_v1.py' in x or b'lgcs_pilot2_launcher_v1.py' in x for x in args)
  if exact or worker:matches.append(dict(pid=pid,failed_installer_exact=exact,LGCS_worker_or_launcher=worker))
 except FileNotFoundError:pass
 except PermissionError:unreadable.append(pid)
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),targets=rows,matching_processes=matches,unreadable_process_pids=unreadable,processes_seen=len(entries),server_unix_time=time.time(),server_writes=0)))
