"""Bounded, read-only observation; never launches or imports a model."""
from pathlib import Path
import base64, hashlib, json, subprocess, zlib

HERE = Path(__file__).resolve().parent
q = json.loads((HERE / 'SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json').read_bytes())
code = '''import json,socket,os
from pathlib import Path
assert (socket.gethostname(),os.getuid())==('shu-common-25721452-notebook-vtsubp-0',1000)
p=Path(OUTPUT)
r=dict(hostname=socket.gethostname(),output_exists=p.is_dir())
for n in ('failure.json','completion.json','inference_complete.json'):
 f=p/n
 if f.is_file():
  assert f.stat().st_size<=2097152
  r[n]=json.loads(f.read_bytes())
for n in ('events.jsonl','manifest.jsonl','resources.jsonl'):
 f=p/n
 if f.is_file():
  with f.open('rb') as s:s.seek(max(0,f.stat().st_size-131072));b=s.read(131072)
  rows=b.splitlines()
  for row in reversed(rows):
   try:r[n+'_latest']=json.loads(row);break
   except (ValueError,UnicodeDecodeError):pass
print(json.dumps(r))
'''.replace('OUTPUT', repr(q['output']))
compile(code, '<readonly-status>', 'exec')
b64 = base64.b64encode(zlib.compress(code.encode(),9)).decode()
cmd = q['identity']['python_realpath'] + ' -I -S -B -c "exec(__import__(\'zlib\').decompress(__import__(\'base64\').b64decode(\'' + b64 + '\')))"'
assert len(cmd.encode()) <= 2048
p = subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','25','--',cmd], capture_output=True, timeout=35)
receipt = dict(returncode=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace'),command_sha256=hashlib.sha256(cmd.encode()).hexdigest())
out = HERE / 'prediction_execution_attempt_v1'
i=1
while (out / ('readonly_status_%02d.json'%i)).exists():i+=1
with (out / ('readonly_status_%02d.json'%i)).open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2)
print(json.dumps(receipt,ensure_ascii=True))
raise SystemExit(p.returncode)
