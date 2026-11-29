import os,socket,sys,json,hashlib,stat
from pathlib import Path
assert (socket.gethostname(),os.getuid(),str(Path(sys.executable).resolve()),sys.version.split()[0])==('shu-common-25721452-notebook-vtsubp-0', 1000, '/opt/conda/envs/adapointr-mamba/bin/python3.10', '3.10.20')
import subprocess,time
from datetime import datetime
i={'gpu_uuid': 'GPU-1b715c07-735d-20b4-0ec3-5e7d849f49c3', 'gpu_name': 'NVIDIA GeForce RTX 4090 D', 'driver_version': '550.107.02', 'total_MiB': '24564'};r={'idle_used_MiB': 256, 'minimum_start_free_MiB': 20480, 'minimum_disk_bytes': 4294967296, 'rss_bytes': 8589934592};root=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_H_C_FC780_20261129_v1');out=Path('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_H_C_FC780_vtsubp_v1')
for p in (root,out):assert not any(x.is_symlink() for x in (p,*p.parents)) and not os.path.lexists(p)
for p in (root.parent,out.parent):assert p.resolve(strict=True)==p and p.is_dir() and os.access(p,os.W_OK|os.X_OK)
argv=['/usr/bin/nvidia-smi','--id='+i['gpu_uuid'],'--format=csv,noheader,nounits']
a=[x.strip() for x in subprocess.check_output(argv+['--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free'],text=True,timeout=8).strip().split(',')]
assert a[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')]
assert int(a[4])<=r['idle_used_MiB'] and int(a[5])>=r['minimum_start_free_MiB']
assert not subprocess.check_output(argv+['--query-compute-apps=pid'],text=True,timeout=8).strip()
v=os.statvfs(root.parent);free=v.f_bavail*v.f_frsize
assert free>=r['minimum_disk_bytes']+424766 and free>=15032385536
assert time.time()+36000<=datetime.fromisoformat('2026-11-30T15:59:00+00:00').timestamp()
rss=next(int(x.split()[1])*1024 for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmRSS:'));assert rss<=r['rss_bytes']
print(json.dumps(dict(utc=datetime.now().astimezone().isoformat(),GPU=a,disk_free_bytes=free,rss_bytes=rss,new_install_and_output_absent=True,canonical_writable_parents=True,matrix_time_storage_pass=True,group_GPU_window_guaranteed=False)))
