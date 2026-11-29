"""Bounded read-only live B_D status; no formal audit or new model call."""
from pathlib import Path
import base64,json,subprocess,time,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'training_execution_attempt_v1'
def main():
 q=json.loads((HERE/'SBC_B_D_FC780_execution_request_mt93wz_v1.json').read_bytes())
 code='''import json,os,socket
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
root=Path(OUTPUT);result=dict(output_exists=root.is_dir(),formal_training_freeze_audit=False)
for name in ('failure.json','completion.json'):
 p=root/name
 if p.is_file():
  assert not p.is_symlink() and p.stat().st_size<=2097152
  r=json.loads(p.read_bytes())
  result[name]={k:r[k] for k in ('status','request_sha256','counts','seconds','checkpoint','phase','traceback') if k in r}
p=root/'events.jsonl'
if p.is_file():
 with p.open('rb') as f:
  size=p.stat().st_size;offset=max(0,size-131072);f.seek(offset);lines=f.read(131072).splitlines()
 if offset:lines=lines[1:]
 last=None;resource=None
 for line in lines:
  try:r=json.loads(line)
  except json.JSONDecodeError:continue
  if r['event']=='step_complete':last=r['record']
  if r['event']=='resource':resource=r
 if last:result['latest_completed_step']={k:last[k] for k in ('step','epoch','batch_index','L0','total_loss','lr','counts')}
 if resource:result['latest_resource']=resource
 result['event_file_bytes']=size
print(json.dumps(result))
'''.replace('OUTPUT',repr(q['output']))
 compile(code,'<B_D-live-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
 cmd=q['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048
 p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
 assert p.returncode==0,p.stderr
 value=json.loads(p.stdout);name='live_status_'+str(time.time_ns())+'.json'
 with (OUT/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
 print(json.dumps(value))
if __name__=='__main__':main()
