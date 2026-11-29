"""Single bounded read-only progress check; no restart or extra model call."""
from pathlib import Path
import importlib.util
import json
import sys

D=Path(__file__).resolve().parent
E=D/'native6_execution_attempt_v1'/('completion_check_'+sys.argv[1])
E.mkdir(exist_ok=False)
s=importlib.util.spec_from_file_location('lgcs_status',D/'read_server_v1.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p);p.D=E
q=json.loads((D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json').read_bytes())
code='''out=Path(OUTPUT);launch=Path(LAUNCH)
result={}
for key,path in [('launch_result',launch/'launch_result.json'),('completion',out/'completion.json')]:
 result[key]=dict(exists=path.is_file())
 if path.is_file():
  assert path.stat().st_size<=2000000
  v=json.loads(path.read_bytes());result[key]['summary']={k:v[k] for k in ('status','returncode','timed_out','attempts','started','completed','loss','backward','optimizer_step','cases') if k in v}
event_path=out/'events.jsonl';events=[];last_resource=None;failures=[]
if event_path.is_file():
 assert event_path.stat().st_size<=4000000
 with event_path.open(encoding='utf-8') as f:
  for line in f:
   v=json.loads(line)
   if v.get('event')=='resources':last_resource=v
   else:events.append(v)
   if v.get('event') in ('failure','resource_failure'):failures.append(v)
result['nonresource_events']=events;result['last_resource']=last_resource;result['failures']=failures
err=launch/'stderr.log'
if err.is_file():
 with err.open('rb') as f:f.seek(max(0,err.stat().st_size-6000));result['stderr_tail']=f.read(6000).decode('utf-8','replace')
procs=[];unreadable=[]
for f in Path('/proc').iterdir():
 if not f.name.isdigit() or int(f.name)==os.getpid():continue
 try:
  with (f/'cmdline').open('rb') as h:args=h.read(16385)
  assert len(args)<=16384
  if b'lgcs_pilot2_entry_v1.py' in args or b'lgcs_pilot2_launcher_v1.py' in args:procs.append(int(f.name))
 except FileNotFoundError:pass
 except PermissionError:unreadable.append(int(f.name))
result['LGCS_process_pids']=procs;result['unreadable_pids']=unreadable
result['output_files']=[dict(name=f.name,bytes=f.stat().st_size) for f in out.iterdir() if f.is_file()] if out.is_dir() else []
print(json.dumps(result))
'''.replace('OUTPUT',repr(q['output'])).replace('LAUNCH',repr(q['launcher_evidence_root']))
r=p.probe('progress',code)
print(json.dumps(r))
