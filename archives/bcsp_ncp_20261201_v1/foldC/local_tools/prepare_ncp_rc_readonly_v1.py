import json,hashlib,base64,zlib,shlex,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1';O=B/'r_c_final_preparation_v1';O.mkdir(exist_ok=False)
q=json.loads((R/'outputs/bcsp_sbc_20261128_v2/c1_training_preparation_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json').read_bytes())
rows=[]
def walk(x):
 if isinstance(x,dict):
  if all(k in x for k in ('path','bytes','sha256')):rows.append({k:x[k] for k in ('path','bytes','sha256')})
  else:
   for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
for k in ('dependencies','provider','implementation','parent_scope','static_config','p2_support','initialization'):walk(q['parent'][k])
for k in ('native','constructor','capture','adapter','loss','launcher'):walk(q['bindings'][k])
walk(q['checkpoint']);walk(q['chamfer'])
# Scope sources listed by native helper's inherited scope are checked separately after source review.
rows=list({r['path']:r for r in rows}.values());results=[]
for n in range(0,len(rows),12):
 code="import os,socket,json,hashlib,subprocess,shutil,time;from pathlib import Path\nassert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000\nrows="+repr(rows[n:n+12])+"\nr=[]\nfor x in rows:\n p=Path(x['path']);ok=p.is_file() and not any(t.is_symlink() for t in (p,*p.parents));h=hashlib.sha256()\n if ok:\n  with p.open('rb') as f:\n   for b in iter(lambda:f.read(8388608),b''):h.update(b)\n r.append(dict(x,exists=ok,match=ok and p.stat().st_size==x['bytes'] and h.hexdigest()==x['sha256']))\nprint(json.dumps(dict(rows=r,epoch=time.time(),free_bytes=shutil.disk_usage('/home/jovyan').free,GPU=subprocess.check_output(['/usr/bin/nvidia-smi','-i','GPU-383d118a-368c-94e3-166a-cad3efab8fd7','--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],timeout=8).decode())))"
 blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd)
 x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
 (O/('bootstrap_probe_'+str(n)+'.stdout')).write_bytes(x.stdout);(O/('bootstrap_probe_'+str(n)+'.stderr')).write_bytes(x.stderr)
 if x.returncode:raise RuntimeError(x.stdout.decode(errors='replace')+x.stderr.decode(errors='replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));results.append(j)
(O/'bootstrap_readonly_receipt_v1.json').write_text(json.dumps(dict(status='READONLY',results=results),indent=2))
print(json.dumps(dict(checked=len(rows),missing=[r for j in results for r in j['rows'] if not r['match']],free_bytes=results[-1]['free_bytes'],GPU=results[-1]['GPU'])))
