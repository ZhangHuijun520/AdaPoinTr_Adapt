import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
import subprocess
p=subprocess.run(['/usr/bin/nvidia-smi','--id=GPU-1b715c07-735d-20b4-0ec3-5e7d849f49c3','--query-gpu=uuid,name,driver_version,memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)
assert p.returncode==0,p.stderr
print(json.dumps([x.strip() for x in p.stdout.strip().split(',')]))
