"""Bounded failure status only; no retry, update or formal audit claim."""
from pathlib import Path
import base64,hashlib,json,subprocess,zlib
HERE=Path(__file__).resolve().parent;OUT=HERE/'CUDA_execution_attempt_v1'
def main():
    q=json.loads((HERE/'SBC_P1_calibration_execution_request_mt93wz_v1.json').read_bytes())
    code='''import os,socket,json
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-mt93wz-0',1000)
root=Path(OUTPUT);result=dict(output_exists=root.is_dir(),formal_audit=False)
for name in ('failure.json','completion.json'):
 p=root/name
 if p.is_file():
  assert not p.is_symlink() and p.stat().st_size<=1048576
  result[name]=json.loads(p.read_bytes())
p=root/'events.jsonl';counts={};event_counts={};last=[]
if p.is_file():
 assert not p.is_symlink() and p.stat().st_size<=16777216
 for line in p.read_text().splitlines():
  r=json.loads(line);event_counts[r['event']]=event_counts.get(r['event'],0)+1
  if r['event']=='call':counts=r['counts']
  last=(last+[r])[-3:]
result.update(last_call_counts=counts,event_counts=event_counts,last_events=last)
print(json.dumps(result))
'''.replace('OUTPUT',repr(q['output']))
    compile(code,'<P1-failure-readonly>','exec');e=base64.b64encode(zlib.compress(code.encode(),9)).decode()
    cmd=q['identity']['python_realpath']+' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\''+e+'\')))"';assert len(cmd.encode())<=2048
    p=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd],capture_output=True,timeout=35)
    assert p.returncode==0,p.stderr
    v=json.loads(p.stdout)
    with (OUT/'bounded_failure_status_v1.json').open('x',encoding='utf-8') as f:json.dump(v,f,indent=2)
    print(json.dumps(v))
if __name__=='__main__':main()
