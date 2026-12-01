"""Bounded prechecks then unique authorized D Native525 launch. Never retries/resumes."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/d_native525_preparation_v1'
O=B/'prediction_execution_attempt_v1';H='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e'
audit=B/'post_installation_freeze_audit_v1/formal_post_installation_freeze_receipt_v1.json';ar=json.loads(audit.read_bytes())
assert ar['status']=='PASS_FORMAL_NCP_D_NATIVE525_POST_INSTALLATION_FREEZE' and ar['request_sha256']==H
local=B/'pending_request_v1/NCP_NRSKT_D_native525_execution_request_v1.json';assert hashlib.sha256(local.read_bytes()).hexdigest()==H
common='''import os,socket,json,hashlib,subprocess,time,shutil,shlex
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_D_native525_20261201_v1/NCP_NRSKT_D_native525_execution_request_v1.json');b=qp.read_bytes();qh=hashlib.sha256(b).hexdigest();assert qh=='09dc894592b2fd1762cfbb9cae251e4c7ca0057a3537029bc5f5957feebc0d2e';q=json.loads(b)
'''
assets=common+'''
assert len(q['reused_assets'])==176;rr=q['reused_assets']+list(q['bindings'].values());rr=list({r['path']:r for r in rr}.values());assert len(rr)==179
t=time.monotonic();total=0
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p);h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b);total+=len(b);assert time.monotonic()-t<45
 assert h.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
assert {p.name for p in qp.parent.iterdir()}=={qp.name}|{Path(q['bindings'][k]['path']).name for k in ('worker','scope','matrix')}
print(json.dumps(dict(status='PASS_PRELAUNCH176_REUSE_AND_D_NATIVE525_REQUEST',request_sha256=qh,reused_assets=176,verified_files=179,hashed_bytes=total,seconds=time.monotonic()-t)))
'''
contract=common+'''
def J(k):return json.loads(clean(q['bindings'][k]['path']).read_bytes())
assert q['schema']=='bcsp-ncp-D-native525-v1' and q['fold']=='D' and q['identity']==q['parent']['identity'] and not q['execution_authorized']
g=J('group_budget');sc=J('scope');m=J('matrix');ids=sc['case_ids'];arms=list('NRSKT')
assert len(set(ids))==len(ids)==105 and q['arms']==sc['arms']==arms and q['counts']==sc['counts']
assert q['counts']['forward']==525 and all(v==0 for k,v in q['counts'].items() if k!='forward')
assert sc['schedule']==[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(arms) for j,c in enumerate(ids)]
assert set(sc['checkpoints'])==set(arms) and set(m['arms'])==set('RSKT')
assert g['user_GPU_reservation_confirmed'] and g['GPU_UUID']==q['identity']['gpu_uuid'] and g['GPU_reserved_seconds']>=21600 and g['total_remaining_seconds']==72000 and g['required_group_free_bytes']==20132659200
assert time.time()+72000<=1796227140
print(json.dumps(dict(status='PASS_FROZEN_D_NATIVE525_CONTRACT',request_sha256=qh,cases=105,forward=525,deadline_epoch=1796227140)))
'''
device=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
gpu=[s.strip() for s in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')];assert gpu[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(gpu[4])<=256 and int(gpu[5])>=20480,gpu
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(qp.parent).free;assert free>=20132659200 and time.time()+72000<1796227140,(free,time.time())
mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024;assert mem>=8589934592
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p)) and Path(p).parent.is_dir()
assert not os.environ.get('LD_PRELOAD') and shutil.which('tmux') and subprocess.run(['tmux','has-session','-t','=ncp_D_Native525_o1g2ql_v1'],capture_output=True).returncode!=0
print(json.dumps(dict(status='PASS_DEVICE_RESOURCES_FRESH_CONTROLS',GPU=gpu,free_bytes=free,available_memory_bytes=mem,epoch=time.time())))
'''
launch=common+'''
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p))
assert time.time()+72000<1796227140 and shutil.disk_usage(qp.parent).free>=20132659200
session='ncp_D_Native525_o1g2ql_v1';assert subprocess.run(['tmux','has-session','-t','='+session],capture_output=True).returncode!=0
a=dict(schema='bcsp-development-authorization-v1',request_sha256=qh,explicit_user_authorization=True,user_authorization_text='User explicitly authorized the audited D Native525 v1 request SHA256 '+qh+' for one D Native525 attempt after condition revalidation; no retry,resume,evaluation or BNCal.');b=json.dumps(a,sort_keys=True,indent=2).encode();ah=hashlib.sha256(b).hexdigest()
r=dict(schema='bcsp-development-runtime-v1',request_sha256=qh,authorization_sha256=ah);rb=json.dumps(r,sort_keys=True,indent=2).encode();rh=hashlib.sha256(rb).hexdigest()
for p,data in [(q['control_paths'][1],b),(q['control_paths'][2],rb)]:
 with clean(p).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
argv=[q['identity']['python_realpath'],'-I','-S','-B',q['bindings']['launcher']['path']]
for k,v in [('request',str(qp)),('request-sha256',qh),('authorization',q['control_paths'][1]),('authorization-sha256',ah),('runtime',q['control_paths'][2]),('runtime-sha256',rh)]:argv+=['--'+k,v]
cmd=shlex.join(argv);x=subprocess.run(['tmux','new-session','-d','-s',session,'-c',q['parent']['project'],cmd,';','set-option','-t',session,'remain-on-exit','on'],capture_output=True,text=True,timeout=10);assert x.returncode==0,x.stderr
print(json.dumps(dict(status='SINGLE_D_NATIVE525_LAUNCH_SUBMITTED',request_sha256=qh,authorization_sha256=ah,runtime_sha256=rh,session=session,output=q['output'],automatic_retry=False,resume=False,evaluation=False,BNCal=False)))
'''
calls=[]
for name,code in [('readonly176_assets',assets),('readonly_contract',contract),('readonly_device_resources',device),('single_launch',launch)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x',encoding='utf-8') as f:json.dump(dict(action='USER_AUTHORIZED_D_NATIVE525_V1_ONCE',request_sha256=H,authorization_user_message='独立授权单次预测（上一条审计回执所列 SHA256 '+H+'）',audit_sha256=hashlib.sha256(audit.read_bytes()).hexdigest(),automatic_retry=False,resume=False,calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls]),f,indent=2,ensure_ascii=False)
for name,code,cmd in calls:
 (O/(name+'_source.py')).write_text(code,encoding='utf-8')
 try:x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','50','--',cmd],capture_output=True,timeout=60)
 except BaseException as e:
  with (O/'failure.json').open('x') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',phase=name,error=repr(e)),f)
  raise
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:
  with (O/'failure.json').open('x') as f:json.dump(dict(status='FAILED_STOP_NO_RETRY',phase=name,returncode=x.returncode),f)
  raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')))
 with (O/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
 print(json.dumps(j))
