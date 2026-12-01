from pathlib import Path
import ast,base64,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1';O=B/(sys.argv[1] if len(sys.argv)>1 else 'prediction_status_readonly_v1')
code="""import os,socket,json,hashlib,subprocess,time
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
qp=Path('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_D_native525_20261201_v1/NCP_NRSKT_D_native525_execution_request_v1.json');b=qp.read_bytes();assert hashlib.sha256(b).hexdigest()=='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e';q=json.loads(b);out=Path(q['output']);session='ncp_D_Native525_o1g2ql_v1'
p=subprocess.run(['tmux','list-panes','-t',session,'-F','#{pane_dead} #{pane_dead_status} #{pane_pid}'],capture_output=True,text=True,timeout=8)
r=dict(epoch=time.time(),pane_status=p.stdout.strip(),pane_query_returncode=p.returncode,output_exists=out.is_dir(),files=[],last_events=[],remote_writes=0)
if out.is_dir():
 r['saved_predictions']=sum(p.is_file() and p.suffix=='.npz' for p in (out/'predictions').glob('*.npz'))
 r['files']=[dict(name=x.name,bytes=x.stat().st_size) for x in out.iterdir() if x.is_file()]
 for n in ('failure.json','completion.json'):
  x=out/n
  if x.is_file():assert x.stat().st_size<=262144;r[n]=json.loads(x.read_bytes())
 x=out/'events.jsonl'
 if x.is_file():
  with x.open('rb') as f:f.seek(max(0,x.stat().st_size-20000));tail=f.read(20000).decode('utf-8','replace')
  r['last_events']=tail.splitlines()[-5:]
if p.returncode==0 and p.stdout.strip().startswith('1 '):
 c=subprocess.run(['tmux','capture-pane','-p','-t',session,'-S','-80'],capture_output=True,text=True,timeout=8);r['terminal_tail']=c.stdout[-14000:]
print(json.dumps(r))
"""
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
(O/'stdout.bin').write_bytes(x.stdout);(O/'stderr.bin').write_bytes(x.stderr)
if x.returncode:raise RuntimeError(x.stdout.decode(errors='replace')+x.stderr.decode(errors='replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));(O/'status_receipt.json').write_text(json.dumps(j,indent=2));f=j.get('failure.json') or {};c=j.get('completion.json') or {};events=[]
for row in j['last_events']:
 try:
  obj=json.loads(row)
 except ValueError:
  continue
 event=obj.get('event');counts=obj.get('counts') or obj.get('record',{}).get('counts')
 events.append(dict(event=event,counts=counts))
print(json.dumps(dict(pane=j['pane_status'],pane_query_returncode=j['pane_query_returncode'],files=j['files'],saved_predictions=j.get('saved_predictions',0),events=events,failure=dict(phase=f.get('phase'),counts=f.get('counts'),traceback=f.get('traceback','').splitlines()[-2:]) if f else None,completion=dict(status=c.get('status'),counts=c.get('counts'),archive=c.get('archive')) if c else None)))
