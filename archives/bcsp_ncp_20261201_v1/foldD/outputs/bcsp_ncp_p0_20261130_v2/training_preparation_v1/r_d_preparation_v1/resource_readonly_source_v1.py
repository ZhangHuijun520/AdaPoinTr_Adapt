import os,socket,json,hashlib,subprocess,time,shutil,shlex
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_R_C_FC780_execution_request_v6.json');b=qp.read_bytes();qh=hashlib.sha256(b).hexdigest();assert qh=='d529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc';q=json.loads(b)

i=q['identity'];x='/home/jovyan/adapointr_work/PoinTr';p=Path(x)
g=[z.strip() for z in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')]
assert g[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(g[4])<=256 and int(g[5])>=20480,g
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(p).free;now=time.time();assert free>=20132659200 and now+72000<1796227140
mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024;assert mem>=8589934592
assert subprocess.check_output([i['python_realpath'],'--version'],timeout=5).decode().strip()=='Python '+i['python_version']
targets=[p/'third_party/bcsp_ncp_R_D_FC780_o1g2ql_20261201_v1',p/'logs/cranial_bcsp_fullmamba/NCP_R_D_FC780_o1g2ql_20261201_v1']
assert all(not os.path.lexists(clean(str(t))) and t.parent.is_dir() and os.access(t.parent,os.W_OK) for t in targets)
assert not os.environ.get('LD_PRELOAD') and shutil.which('tmux') and subprocess.run(['tmux','has-session','-t','=ncp_R_D_FC780_o1g2ql_v1'],capture_output=True).returncode!=0
print(json.dumps(dict(status='PASS_D_TARGETS_SAME_GPU_RESOURCES',gpu=g,free_bytes=free,sys_mem_available_bytes=mem,epoch=now,deadline_epoch=1796227140,missing_targets=list(map(str,targets)),remote_writes=0)))
