import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import subprocess,time
targets=['/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_lgcs_pilot2_20261129_iu955s_v1','/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_v1','/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/LGCS_P0_A_first2_iu955s_launch_v1']
rows=[]
for s in targets:
 p=Path(s);rows.append(dict(path=s,absent=not os.path.lexists(p),parent_canonical=p.parent.resolve()==p.parent,parent_is_dir=p.parent.is_dir(),parent_writable=os.access(p.parent,os.W_OK|os.X_OK),symlinks=[str(x) for x in p.parents if x.is_symlink()]))
gpu=subprocess.check_output(['/usr/bin/nvidia-smi','--id=GPU-8d14c403-a24c-d914-a68d-9eb0f8544fff','--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],text=True,timeout=8).strip()
v=os.statvfs('/home/jovyan'); print(json.dumps(dict(targets=rows,GPU=gpu,disk_free_bytes=v.f_bavail*v.f_frsize,server_unix_time=time.time(),server_writes=0)))
