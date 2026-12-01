"""Bounded read-only1290-asset/device/new-target check; no model imports or writes."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,shutil,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
O=B/'source_only_revision_v3';F=O/'pending_request_v3';D=O/'server_readonly_v3'
qp=F/'NCP_R_C_FC780_execution_request_v3.json';raw=qp.read_bytes();assert hashlib.sha256(raw).hexdigest()=='0fcf758bb16309a8c5924eb28ca468bdf106ca1a2157c31078db14febbfadbd8';q=json.loads(raw)
idx=json.loads((F/'future_payload_sources_v3.json').read_bytes());assert len(idx['reused_assets'])==1290 and idx['reused_assets']==q['reused_assets']
canon=lambda rows:hashlib.sha256(json.dumps(sorted(rows,key=lambda r:r['path']),sort_keys=True,separators=(',',':')).encode()).hexdigest()
rh=canon(idx['reused_assets']);fd=B/'timm_binding_revision_v2/post_training_failure_freeze_audit_v2';failure=json.loads((fd/'formal_failure_freeze_and_import_review_receipt_v2.json').read_bytes())
extras=failure['controls'][1:]+failure['failure_artifacts'];assert len(extras)==4
common='''import os,socket,json,hashlib,time,subprocess,shutil
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_FC780_o1g2ql_20261130_v1/NCP_R_C_FC780_execution_request_v2.json');b=qp.read_bytes();h=hashlib.sha256(b).hexdigest();assert h=='e914fdcaefe2d8e0dcffd60599ad26f4343da88731b7acf17f73f88b2bf55277';q=json.loads(b)
'''
assets=common+'''
rr=q['reused_assets']+list(q['bindings'].values())+[dict(path=str(qp),bytes=len(b),sha256=h),dict(path=str(qp.parent/'NCP_R_C_FC780_execution_request_v1.json'),bytes=370237,sha256=q['revision']['supersedes_request_sha256'])]+EXTRAS
rr=[{k:r[k] for k in ('path','bytes','sha256')} for r in rr];rr=list({r['path']:r for r in rr}.values());assert len(rr)==1290
digest=hashlib.sha256(json.dumps(sorted(rr,key=lambda r:r['path']),sort_keys=True,separators=(',',':')).encode()).hexdigest();assert digest==ROWHASH
t=time.monotonic();total=0
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];hh=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):hh.update(b);total+=len(b);assert time.monotonic()-t<45
 assert hh.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
print(json.dumps(dict(status='PASS_ALL1290_FROZEN_REUSE_ASSETS',assets=1290,binding_list_sha256=digest,hashed_bytes=total,seconds=time.monotonic()-t,remote_writes=0)))
'''.replace('EXTRAS',repr(extras)).replace('ROWHASH',repr(rh))
root=q['install_root'];targets=[root,q['output']]+q['control_paths']+[r['remote'] for r in idx['files']];targets=list(dict.fromkeys(targets));unpacked=sum(r['bytes'] for r in idx['files'])
device=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
gpu=[s.strip() for s in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')];assert gpu[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(gpu[4])<=256 and int(gpu[3])-int(gpu[4])>=20480
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(qp.parent).free;assert free>=MINFREE and time.time()+72000<=1796227140
mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024;assert mem>=8589934592
print(json.dumps(dict(status='PASS_DEVICE_GROUP_RESOURCE_LIMITS',hostname=socket.gethostname(),identity=i,GPU=gpu,free_bytes=free,available_memory_bytes=mem,epoch=time.time(),remote_writes=0)))
'''.replace('MINFREE',str(20132659200+unpacked))
paths=common+'\npaths='+repr(targets)+'''
for s in paths:assert not os.path.lexists(clean(s)),s
for s in [NEWROOT,NEWOUT]:p=clean(s);assert p.parent.is_dir() and os.access(p.parent,os.W_OK)
print(json.dumps(dict(status='PASS_ALL_V3_TARGETS_ABSENT',absent=paths,remote_writes=0,epoch=time.time())))
'''.replace('NEWROOT',repr(root)).replace('NEWOUT',repr(q['output']))
calls=[]
for name,code in [('reused1290',assets),('device_resources',device),('new_targets',paths)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
D.mkdir(exist_ok=False);result={}
for name,code,cmd in calls:
 (D/(name+'_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (D/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));result[name]=j
 with (D/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
 print(name,j['status'])
assert result['device_resources']['identity']==q['identity']
local_free=shutil.disk_usage('E:/').free;assert local_free>=38654705664
final=dict(status='PASS_READONLY_V3_DEVICE1290_TARGETS_READY_FOR_LOCAL_TRANSPORT',request_sha256=hashlib.sha256(raw).hexdigest(),reused_assets=1290,binding_list_sha256=rh,resources=result['device_resources'],targets=result['new_targets'],assets=result['reused1290'],local_free_bytes=local_free,staged_required_free_bytes=20132659200,minimum_preinstall_free_bytes=20132659200+unpacked,remaining_group_seconds=72000,deadline_Beijing='2026-12-02 23:59',GPU_reservation='Prior explicit6h cumulative reservation retained; current idle snapshot is not a guarantee of future availability.',remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)
with (D/'readiness_receipt_v3.json').open('x',encoding='utf-8') as f:json.dump(final,f,indent=2)
print(json.dumps(dict(status=final['status'],free_GiB=result['device_resources']['free_bytes']/1024**3,local_free_GiB=local_free/1024**3,targets=len(targets),reused_assets=1290)))
