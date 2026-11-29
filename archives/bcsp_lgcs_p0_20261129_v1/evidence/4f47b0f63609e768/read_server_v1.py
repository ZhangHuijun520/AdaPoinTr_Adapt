"""Bounded stdlib-only reads. No installation, CUDA import or model execution."""
from pathlib import Path
import base64
import json
import subprocess
import zlib

D=Path(__file__).resolve().parent
HOST='shu-common-25721452-notebook-iu955s-0'
PYTHON='/opt/conda/envs/adapointr-mamba/bin/python3.10'

def put(p,v):
    with p.open('x',encoding='utf-8') as f: json.dump(v,f,indent=2,ensure_ascii=False)

def probe(name,code,timeout=30):
    code="import os,socket,sys,json\nfrom pathlib import Path\nassert socket.gethostname()=="+repr(HOST)+"\n"+code
    compile(code,'<LGCS-readonly>','exec')
    blob=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd=PYTHON+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+blob+'\')))"'
    assert len(cmd.encode())<=2048
    (D/(name+'_read.py')).write_text(code,encoding='utf-8')
    r=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout',str(timeout),'--',cmd],capture_output=True,timeout=timeout+10)
    # WSL warnings are stderr; server JSON must be strict stdout.
    v=dict(returncode=r.returncode,stdout=r.stdout.decode('utf-8','replace'),stderr=r.stderr.decode('utf-8','replace'),command_bytes=len(cmd.encode()))
    put(D/(name+'_transport.json'),v)
    assert r.returncode==0,(name,r.returncode)
    result=json.loads(v['stdout']); put(D/(name+'.json'),result)
    return result

if __name__=='__main__':
    result=probe('identity_resources_v1',"""import subprocess,shutil,time
argv=['/usr/bin/nvidia-smi','--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits']
r=subprocess.run(argv,capture_output=True,text=True,timeout=8)
apps=subprocess.run(['/usr/bin/nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)
print(json.dumps(dict(hostname=socket.gethostname(),uid=os.getuid(),python_realpath=str(Path(sys.executable).resolve()),python_version=sys.version.split()[0],GPU_returncode=r.returncode,GPU=r.stdout.strip(),GPU_stderr=r.stderr.strip(),apps_returncode=apps.returncode,compute_pids=apps.stdout.strip(),disk_free_bytes=shutil.disk_usage('/home/jovyan').free,available_memory_line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')),server_unix_time=time.time())))
"""
    )
    print(json.dumps(result))
