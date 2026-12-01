"""Read-only single-run status; no restart, audit or tensor operations."""
from pathlib import Path
import base64,zlib,json,shlex,subprocess,sys
code='''import socket,json,subprocess
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0'
o=Path('/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_reference550_o1g2ql_20261130_v1');r=dict(saved_new_reference_files=len(list(o.glob('*_native_reference.npz'))) if o.is_dir() else 0)
for n in ('completion.json','failure.json','watchdog_failure.json','restoration.json','resources.json'):
 p=o/n
 if p.is_file() and p.stat().st_size<524288:r[n]=json.loads(p.read_bytes())
p=o/'reference_index630.json'
if p.is_file() and p.stat().st_size<2097152:
 j=json.loads(p.read_bytes());r['reference_index_summary']=dict(status=j['status'],folds={f:dict(cases=len(v['cases']),formal_freeze_pass=v['formal_freeze_pass']) for f,v in j['folds'].items()})
x=subprocess.run(['tmux','list-panes','-t','ncp_reference550_o1g2ql_v1','-F','#{pane_dead} #{pane_dead_status}'],capture_output=True,text=True,timeout=5);r['pane_status']=x.stdout.strip()
if x.returncode==0:
 x=subprocess.run(['tmux','capture-pane','-p','-t','ncp_reference550_o1g2ql_v1','-S','-35'],capture_output=True,text=True,timeout=5);r['terminal_tail']=x.stdout[-8000:]
print(json.dumps(r))
'''
blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))'])
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','15','--',cmd],capture_output=True,timeout=25);assert x.returncode==0,x.stdout.decode('utf-8','replace');j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
O=Path(__file__).resolve().parent.parent/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/reference550_materialization_preparation_v1/materialization_execution_attempt_v1'
with (O/(sys.argv[1] if len(sys.argv)>1 else 'status_initial_v1.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:({a:b for a,b in v.items() if a not in ('files','model_before','model_after','rng_before','rng_after')} if isinstance(v,dict) else v) for k,v in j.items()}))
