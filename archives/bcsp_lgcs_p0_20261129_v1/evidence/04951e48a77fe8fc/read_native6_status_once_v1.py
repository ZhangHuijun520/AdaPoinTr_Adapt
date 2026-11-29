"""Read current launch files/tail only; no restart or diagnosis reinterpretation."""
from pathlib import Path
import importlib.util
import json
D=Path(__file__).resolve().parent
E=D/'native6_execution_attempt_v1/status_readonly_v1'
E.mkdir(exist_ok=False)
s=importlib.util.spec_from_file_location('native6_status_read',D/'read_server_v1.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.D=E
q=json.loads((D/'final_freeze_v1/LGCS_P0_A_first2_native6_execution_request_iu955s_v1.json').read_bytes())
code='''paths=PATHS
out=[]
for s in paths:
 p=Path(s);row=dict(path=s,exists=p.is_file())
 if p.is_file():
  with p.open('rb') as f:
   n=p.stat().st_size;f.seek(max(0,n-8000));b=f.read(8000)
  row.update(bytes=n,tail=b.decode('utf-8','replace'))
 out.append(row)
print(json.dumps(dict(files=out,server_writes=0)))
'''.replace('PATHS',repr([q['launcher_evidence_root']+'/'+n for n in ('launch_result.json','stderr.log','stdout.log')]+[q['output']+'/'+n for n in ('completion.json','events.jsonl')]))
result=m.probe('launch_progress',code)
print(json.dumps(result))
