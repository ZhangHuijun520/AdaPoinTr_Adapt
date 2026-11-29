import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import subprocess,shutil,time
argv=['/usr/bin/nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits']
r=subprocess.run(argv,capture_output=True,text=True,timeout=8)
apps=subprocess.run(['/usr/bin/nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),python_realpath=str(Path(sys.executable).resolve()),python_version=sys.version.split()[0],GPU_returncode=r.returncode,GPU=r.stdout.strip(),GPU_stderr=r.stderr.strip(),apps_returncode=apps.returncode,compute_pids=apps.stdout.strip(),disk_free_bytes=shutil.disk_usage('/home/jovyan').free,available_memory_line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')),server_unix_time=time.time())))
