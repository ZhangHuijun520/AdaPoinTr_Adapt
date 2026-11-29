import os,socket,sys,json
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-iu955s-0'
import subprocess,time
i={'hostname': 'shu-common-25721452-notebook-iu955s-0', 'uid': 1000, 'python_realpath': '/opt/conda/envs/adapointr-mamba/bin/python3.10', 'python_version': '3.10.20', 'gpu_uuid': 'GPU-8d14c403-a24c-d914-a68d-9eb0f8544fff', 'gpu_name': 'NVIDIA GeForce RTX 4090 D', 'driver_version': '550.107.02', 'total_MiB': '24564', 'torch_version': '2.4.1+cu118', 'numpy_version': '2.2.6', 'timm_version': '1.0.27', 'torch_cuda_version': '11.8'}
assert os.getuid()==i['uid'] and str(Path(sys.executable).resolve())==i['python_realpath'] and sys.version.split()[0]==i['python_version']
base=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
gpu=subprocess.check_output(base+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8).strip()
fields=[x.strip() for x in gpu.split(',')]
assert fields[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
apps=subprocess.check_output(base+['--query-compute-apps=pid'],text=True,timeout=8).strip()
v=os.statvfs('/home/jovyan')
print(json.dumps(dict(hostname=socket.gethostname(),GPU=gpu,compute_pids=apps,disk_free_bytes=v.f_bavail*v.f_frsize,server_unix_time=time.time())))
