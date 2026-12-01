"""Read-only115 exact reused assets plus device/resources and new-root absence."""
from pathlib import Path
import ast,base64,json,shlex,subprocess,zlib
R=Path(__file__).resolve().parent.parent;B=R/'outputs/bcsp_ncp_p0_20261130_v2';O=B/'training_preparation_v1/reference550_materialization_preparation_v1/server_readonly_v1'
oldfreeze=json.loads((B/'p1_cuda_preparation_v1/post_CUDA_failure_freeze_audit_v1/freeze_receipt_v1.json').read_bytes());completion_hash=next(r['sha256'] for r in oldfreeze['files'] if r['name']=='completion.json')
code='''import socket,os,json,hashlib,subprocess,shutil,time
from pathlib import Path
t=time.monotonic();used=0
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
base=clean('/home/jovyan/adapointr_work/PoinTr');old=base/'third_party/bcsp_ncp_p1_o1g2ql_20261130_v1';b=(old/'NCP_P1_CUDA_execution_request_o1g2ql_v1.json').read_bytes();assert hashlib.sha256(b).hexdigest()=='41c1ad0a6dde826457d12d2835c9c57145887dbf47fb913fc9cb7f1d8ffce8b3';q=json.loads(b)
m=json.loads(Path(q['binding_manifest']['path']).read_bytes());b=(Path(q['output'])/'completion.json').read_bytes();assert hashlib.sha256(b).hexdigest()==COMPHASH;cp=json.loads(b)
rows=q['dependencies']+[q['sources'][k] for k in ('runtime','binding','legacy','chamfer','mlp','head')]
for f in m['folds'].values():rows += [f['states']['N']['file']]+[r['file'] for r in f['cases'].values()]
rows += [dict(path=q['output']+'/'+r['name'],bytes=r['bytes'],sha256=r['sha256']) for r in cp['files'] if r['name'].endswith('_native_reference.pth')]
rows=list({r['path']:r for r in rows}.values());assert len(rows)==115
for r in rows:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):used+=len(b);assert used<2147483648 and time.monotonic()-t<45;h.update(b)
 assert h.hexdigest()==r['sha256'] and (s.st_size,s.st_mtime_ns)==(p.stat().st_size,p.stat().st_mtime_ns)
i=q['identity'];x=subprocess.run(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8);assert x.returncode==0,x.stderr
gpu=[v.strip() for v in x.stdout.strip().split(',')];assert gpu[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(gpu[4])<=256 and int(gpu[3])-int(gpu[4])>=20480
free=shutil.disk_usage(base).free;assert free>=20132659200 and time.time()+72000<q['deadline_epoch']
assert int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024>=8589934592
paths=[base/'third_party/bcsp_ncp_reference550_o1g2ql_20261130_v1',base/'logs/cranial_bcsp_fullmamba/NCP_reference550_o1g2ql_20261130_v1']
for p in paths:assert not os.path.lexists(clean(p)) and p.parent.is_dir() and os.access(p.parent,os.W_OK)
print(json.dumps(dict(status='PASS_READONLY_REFERENCE550_PREPARATION',hostname=socket.gethostname(),GPU=gpu,free_disk_bytes=free,reused_assets=rows,hashed_bytes=used,absent_targets=[str(p) for p in paths],epoch=time.time(),seconds=time.monotonic()-t,remote_writes=0,model_imports=0)))
'''.replace('COMPHASH',repr(completion_hash))
ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,len(cmd.encode())
O.mkdir(exist_ok=False);(O/'readonly_source.py').write_text(code,encoding='utf-8')
x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
 with (O/(k+'.bin')).open('xb') as f:f.write(b)
if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
with (O/'readiness_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
print(json.dumps({k:j[k] for k in ('status','hostname','GPU','free_disk_bytes','hashed_bytes','absent_targets','seconds')}))
