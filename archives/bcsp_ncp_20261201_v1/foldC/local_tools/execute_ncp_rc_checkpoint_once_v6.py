"""Bounded prechecks then unique authorized R_C FC780 launch. Never retries/resumes."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/checkpoint_readback_revision_v6'
O=B/'training_execution_attempt_v6';H='d529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc'
audit=B/'post_installation_freeze_audit_v6/formal_post_installation_freeze_receipt_v6.json';ar=json.loads(audit.read_bytes())
assert ar['status']=='PASS_FORMAL_V6_CHECKPOINT_READBACK_POST_INSTALLATION_FREEZE' and ar['request_sha256']==H
local=B/'pending_request_v6/NCP_R_C_FC780_execution_request_v6.json';assert hashlib.sha256(local.read_bytes()).hexdigest()==H
common='''import os,socket,json,hashlib,subprocess,time,shutil,shlex
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3/NCP_R_C_FC780_execution_request_v6.json');b=qp.read_bytes();qh=hashlib.sha256(b).hexdigest();assert qh=='d529bcf0df883896f815b36c15c155832b9df736079906212b017c18d531dafc';q=json.loads(b)
'''
assets=common+'''
assert len(q['reused_assets'])==1314;rr=q['reused_assets']+list(q['bindings'].values());rr=list({r['path']:r for r in rr}.values());assert len(rr)==1315
t=time.monotonic();total=0
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p);h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b);total+=len(b);assert time.monotonic()-t<45
 assert h.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
old=[r for r in q['reused_assets'] if Path(r['path']).parent==qp.parent];assert len(old)==11
assert {p.name for p in qp.parent.iterdir()}=={qp.name,Path(q['bindings']['worker']['path']).name}|{Path(r['path']).name for r in old}
print(json.dumps(dict(status='PASS_PRELAUNCH1314_REUSE_AND_V6_REQUEST',request_sha256=qh,reused_assets=1314,verified_files=1315,hashed_bytes=total,seconds=time.monotonic()-t)))
'''
contract=common+'''
def J(k):return json.loads(clean(q['bindings'][k]['path']).read_bytes())
assert q['revision']['version']==6 and q['revision']['project_cache_permission_expansion'] is False
assert q['identity']==q['parent']['identity'] and q['identity']['timm_version']=='1.0.27' and q['arm']=='R' and q['fold']=='C' and not q['execution_authorized']
assert q['counts']==dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0,exposures=6240,dropped_positions=60)
assert q['lambda_band']==.00398726344172444 and q['lambda_NCP']==.09999999403953552
g=J('group_budget');assert g['user_GPU_reservation_confirmed'] and g['GPU_reserved_seconds']>=21600 and g['total_remaining_seconds']==72000 and g['required_group_free_bytes']==20132659200 and g['foldD_requires_C_archive_hash_verification_and_authorized_cleanup_receipt']
assert time.time()+72000<=1796227140
idx=J('reference_index');m=J('manifest');order=J('order')
for f in ('C','D'):assert idx['folds'][f]['formal_freeze_pass'] and len(idx['folds'][f]['cases'])==315 and set(idx['folds'][f]['cases'])==set(m['folds'][f]['cases'])
assert order['fold']=='C' and len(order['steps'])==len(order['batch_content_sha256_by_step'])==780 and order['canonical_case_ids']==m['folds']['C']['canonical_ids']
assert q['checkpoint']['sha256']==J('initial')['mother']['sha256']==m['folds']['C']['mother_sha256']=='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'
print(json.dumps(dict(status='PASS_FROZEN_R_C_780_AND_BOTHFOLD630_CONTRACT',request_sha256=qh,reference_cases=630,group_remaining_seconds=72000,deadline_epoch=1796227140)))
'''
device=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
gpu=[s.strip() for s in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')];assert gpu[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(gpu[4])<=256 and int(gpu[3])-int(gpu[4])>=20480,gpu
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(qp.parent).free;assert free>=20132659200 and time.time()+72000<1796227140,(free,time.time())
mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024;assert mem>=8589934592
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p)) and Path(p).parent.is_dir()
assert not os.environ.get('LD_PRELOAD') and shutil.which('tmux') and subprocess.run(['tmux','has-session','-t','=ncp_R_C_FC780_o1g2ql_v6'],capture_output=True).returncode!=0
print(json.dumps(dict(status='PASS_DEVICE_RESOURCES_FRESH_CONTROLS',GPU=gpu,free_bytes=free,available_memory_bytes=mem,epoch=time.time())))
'''
launch=common+'''
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p))
assert time.time()+72000<1796227140 and shutil.disk_usage(qp.parent).free>=20132659200
session='ncp_R_C_FC780_o1g2ql_v6';assert subprocess.run(['tmux','has-session','-t','='+session],capture_output=True).returncode!=0
a=dict(schema='bcsp-development-authorization-v1',request_sha256=qh,explicit_user_authorization=True,user_authorization_text='User explicitly authorized the audited v6 checkpoint-readback request SHA256 '+qh+' for one R_C FC780 attempt after condition revalidation; no retry,resume,evaluation or BNCal.');b=json.dumps(a,sort_keys=True,indent=2).encode();ah=hashlib.sha256(b).hexdigest()
r=dict(schema='bcsp-development-runtime-v1',request_sha256=qh,authorization_sha256=ah);rb=json.dumps(r,sort_keys=True,indent=2).encode();rh=hashlib.sha256(rb).hexdigest()
for p,data in [(q['control_paths'][1],b),(q['control_paths'][2],rb)]:
 with clean(p).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
argv=[q['identity']['python_realpath'],'-I','-S','-B',q['bindings']['launcher']['path']]
for k,v in [('request',str(qp)),('request-sha256',qh),('authorization',q['control_paths'][1]),('authorization-sha256',ah),('runtime',q['control_paths'][2]),('runtime-sha256',rh)]:argv+=['--'+k,v]
cmd=shlex.join(argv);x=subprocess.run(['tmux','new-session','-d','-s',session,'-c',q['parent']['project'],cmd,';','set-option','-t',session,'remain-on-exit','on'],capture_output=True,text=True,timeout=10);assert x.returncode==0,x.stderr
print(json.dumps(dict(status='SINGLE_R_C_FC780_LAUNCH_SUBMITTED',request_sha256=qh,authorization_sha256=ah,runtime_sha256=rh,session=session,output=q['output'],automatic_retry=False,resume=False,evaluation=False,BNCal=False)))
'''
calls=[]
for name,code in [('readonly1314_assets',assets),('readonly_contract',contract),('readonly_device_resources',device),('single_launch',launch)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x',encoding='utf-8') as f:json.dump(dict(action='USER_AUTHORIZED_NEW_V6_R_C_FC780_ONCE',request_sha256=H,authorization_user_message='单独授权完整 SHA256，启动前须重验 1,314 份复用资产、设备资源和目标路径。',audit_sha256=hashlib.sha256(audit.read_bytes()).hexdigest(),automatic_retry=False,resume=False,calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls]),f,indent=2,ensure_ascii=False)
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
