import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import hashlib,stat
p=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='63ed363e1925c2f368c37bb7a79a22d4f33fd374469424577ba44077b68beac0'
q=json.loads(b)
assert os.getuid()==q['identity']['uid'] and str(Path(sys.executable).resolve())==q['identity']['python_realpath']
import subprocess,time
paths=[q['output'],q['launcher_evidence_root'],q['controls']['authorization'],q['controls']['runtime']]
absent=[dict(path=s,absent=not os.path.lexists(s)) for s in paths]
entries=[p for p in Path('/proc').iterdir() if p.name.isdigit()];assert len(entries)<=8192
matching=[];unreadable=[]
for p in entries:
 if int(p.name)==os.getpid():continue
 try:
  with (p/'cmdline').open('rb') as f:args=f.read(16385)
  assert len(args)<=16384
  if any(x in args for x in (b'lgcs_pilot2_entry_v1.py',b'lgcs_pilot2_launcher_v1.py')):matching.append(int(p.name))
 except FileNotFoundError:pass
 except PermissionError:unreadable.append(int(p.name))
i=q['identity'];gpu=subprocess.check_output(['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],text=True,timeout=8).strip()
v=os.statvfs(q['install_root'])
print(json.dumps(dict(paths=absent,LGCS_worker_launcher_pids=matching,unreadable_process_pids=unreadable,processes_seen=len(entries),GPU=gpu,disk_free_bytes=v.f_bavail*v.f_frsize,server_unix_time=time.time(),payloads_executed=False)))
