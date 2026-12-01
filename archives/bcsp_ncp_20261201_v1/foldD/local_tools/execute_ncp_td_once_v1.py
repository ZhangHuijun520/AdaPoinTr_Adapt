"""Revalidate the frozen Fold D T request and launch it once after explicit authorization."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/t_d_pair_preparation_v1'
O=B/'training_execution_attempt_v1'
H='ddfa792e63f65f800904c4ec40c05002d4791c4ca048d8cb7b6375a9036135d1'
audit=B/'post_installation_freeze_audit_v1/formal_post_installation_freeze_receipt_v1.json'
assert hashlib.sha256(audit.read_bytes()).hexdigest()=='f4223fb01fbe228280e6d1c9d12e9363c8edb22a9ae9e47b4ba3bf06b2c2d4fd'
ar=json.loads(audit.read_bytes())
assert ar['status']=='PASS_FORMAL_NCP_T_D_POST_INSTALLATION_FREEZE' and ar['request_sha256']==H
assert ar['exact_installed_files']==23 and ar['results']['reused_asset_rehash']['verified']==1346
local=B/'pending_request_v1/NCP_T_D_FC780_execution_request_v1.json'
assert hashlib.sha256(local.read_bytes()).hexdigest()==H
common='''import os,socket,json,hashlib,subprocess,time,shutil,shlex
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
qp=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_D_FC780_o1g2ql_20261201_v1/NCP_T_D_FC780_execution_request_v1.json');b=qp.read_bytes();qh=hashlib.sha256(b).hexdigest();assert qh=='ddfa792e63f65f800904c4ec40c05002d4791c4ca048d8cb7b6375a9036135d1';q=json.loads(b)
'''
assets=common+'''
assert len(q['reused_assets'])==1346;rr=q['reused_assets']+list(q['bindings'].values());rr=list({r['path']:r for r in rr}.values());assert len(rr)==1348
t=time.monotonic();total=0
for r in rr:
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'],str(p);h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8388608),b''):h.update(b);total+=len(b);assert time.monotonic()-t<45
 assert h.hexdigest()==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)
installed={Path(r['path']).name for r in rr if Path(r['path']).parent==qp.parent}
assert len(installed)==22 and {p.name for p in qp.parent.iterdir()}==installed|{qp.name}
print(json.dumps(dict(status='PASS_PRELAUNCH1346_REUSE_AND_EXACT_23_FILE_TREE',request_sha256=qh,reused_assets=1346,verified_files=1349,hashed_bytes=total,seconds=time.monotonic()-t)))
'''
contract=common+'''
def J(k):return json.loads(clean(q['bindings'][k]['path']).read_bytes())
assert q['revision']['version']==1 and q['revision']['project_cache_permission_expansion'] is False
assert q['identity']==q['parent']['identity'] and q['identity']['timm_version']=='1.0.27' and q['arm']=='T' and q['fold']=='D' and not q['execution_authorized']
assert q['counts']==dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=10,exposures=6240,dropped_positions=60)
assert q['lambda_band']==.00398726344172444 and q['lambda_NCP']==.09999999403953552
g=J('group_budget');assert g['user_GPU_reservation_confirmed'] and g['GPU_reserved_seconds']>=21600 and g['total_remaining_seconds']==72000 and g['required_group_free_bytes']==20132659200 and g['foldD_requires_C_archive_hash_verification_and_authorized_cleanup_receipt']
assert time.time()+72000<=1796227140
idx=J('reference_index');m=J('manifest');order=J('order')
for f in ('C','D'):assert idx['folds'][f]['formal_freeze_pass'] and len(idx['folds'][f]['cases'])==315 and set(idx['folds'][f]['cases'])==set(m['folds'][f]['cases'])
assert order['fold']=='D' and len(order['steps'])==len(order['batch_content_sha256_by_step'])==780 and order['canonical_case_ids']==m['folds']['D']['canonical_ids']
assert q['checkpoint']['sha256']==J('initial')['mother']['sha256']==m['folds']['D']['mother_sha256']=='90de5ef5b9a20bd141b098ce95f6aafc88f9ab62e4285cef21682c60141c4048'
assert (q['mother_seed'],J('initial')['model_seed'],J('contract')['arms'])==(2026112102,2026112102,['R','S','K','T'])
assert order['source_order_sha256']==q['D_source_order_sha256']
assert J('C_cleanup_receipt')['status']=='VERIFIED_EXACT_551_C_FILE_CLEANUP'
key=hashlib.sha256(json.dumps(order['batch_content_sha256_by_step'],separators=(',',':')).encode()).hexdigest()
rng=J('initial')['starting_RNG_sha256']
for a in ('R_D','S_D','K_D'):
 pa=J(a+'_freeze');r=pa['results']
 assert pa['request_sha256']==q['revision']['paired_'+a+'_request_sha256'] and pa['status']=='PASS_FORMAL_NCP_'+a+'_POST_TRAINING_FREEZE'
 assert r['order_and_counts']['steps']==780 and r['order_and_counts']['batch_content_keys_sha256']==key and r['initial_and_rng']['starting_rng_sha256']==rng
 if a=='S_D':assert r['R_D_pair']['R_D_request_sha256']==q['revision']['paired_R_D_request_sha256']
print(json.dumps(dict(status='PASS_FROZEN_T_D_780_AND_BOTHFOLD630_CONTRACT',request_sha256=qh,reference_cases=630,group_remaining_seconds=72000,deadline_epoch=1796227140)))
'''
device=common+'''
i=q['identity'];v=subprocess.run([i['python_realpath'],'-I','-S','-B','--version'],capture_output=True,text=True,timeout=5);assert v.returncode==0 and v.stdout.strip()=='Python '+i['python_version'] and str(clean(i['python_realpath']).resolve())==i['python_realpath']
gpu=[s.strip() for s in subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-gpu=uuid,name,driver_version,memory.total,memory.used,memory.free','--format=csv,noheader,nounits'],timeout=8).decode().strip().split(',')];assert gpu[:4]==[i[k] for k in ('gpu_uuid','gpu_name','driver_version','total_MiB')] and int(gpu[4])<=256 and int(gpu[5])>=20480,gpu
assert not subprocess.check_output(['/usr/bin/nvidia-smi','-i',i['gpu_uuid'],'--query-compute-apps=pid','--format=csv,noheader,nounits'],timeout=8).decode().strip()
free=shutil.disk_usage(qp.parent).free;assert free>=20132659200 and time.time()+72000<1796227140,(free,time.time())
mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))*1024;assert mem>=8589934592
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p)) and Path(p).parent.is_dir()
assert not os.environ.get('LD_PRELOAD') and shutil.which('tmux') and subprocess.run(['tmux','has-session','-t','=ncp_T_D_FC780_o1g2ql_v1'],capture_output=True).returncode!=0
print(json.dumps(dict(status='PASS_DEVICE_RESOURCES_FRESH_CONTROLS',GPU=gpu,free_bytes=free,available_memory_bytes=mem,epoch=time.time())))
'''
launch=common+'''
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p))
assert time.time()+72000<1796227140 and shutil.disk_usage(qp.parent).free>=20132659200
session=q['tmux_session'];assert session=='ncp_T_D_FC780_o1g2ql_v1';assert subprocess.run(['tmux','has-session','-t','='+session],capture_output=True).returncode!=0
a=dict(schema='bcsp-development-authorization-v1',request_sha256=qh,explicit_user_authorization=True,user_authorization_text='User explicitly authorized the audited Fold D request SHA256 '+qh+' for one T_D FC780 attempt after condition revalidation; no retry,resume,evaluation or BNCal.');b=json.dumps(a,sort_keys=True,indent=2).encode();ah=hashlib.sha256(b).hexdigest()
r=dict(schema='bcsp-development-runtime-v1',request_sha256=qh,authorization_sha256=ah);rb=json.dumps(r,sort_keys=True,indent=2).encode();rh=hashlib.sha256(rb).hexdigest()
for p,data in [(q['control_paths'][1],b),(q['control_paths'][2],rb)]:
 with clean(p).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
argv=[q['identity']['python_realpath'],'-I','-S','-B',q['bindings']['launcher']['path']]
for k,v in [('request',str(qp)),('request-sha256',qh),('authorization',q['control_paths'][1]),('authorization-sha256',ah),('runtime',q['control_paths'][2]),('runtime-sha256',rh)]:argv+=['--'+k,v]
cmd=shlex.join(argv);x=subprocess.run(['tmux','new-session','-d','-s',session,'-c',q['parent']['project'],cmd,';','set-option','-t',session,'remain-on-exit','on'],capture_output=True,text=True,timeout=10);assert x.returncode==0,x.stderr
print(json.dumps(dict(status='SINGLE_T_D_FC780_LAUNCH_SUBMITTED',request_sha256=qh,authorization_sha256=ah,runtime_sha256=rh,session=session,output=q['output'],automatic_retry=False,resume=False,evaluation=False,BNCal=False)))
'''
calls=[]
for name,code in [('readonly1346_assets',assets),('readonly_contract',contract),('readonly_device_resources',device),('single_launch',launch)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False)
with (O/'claim.json').open('x',encoding='utf-8') as f:json.dump(dict(action='USER_AUTHORIZED_T_D_FC780_ONCE',request_sha256=H,authorization_user_message='单独授权以下完整请求 SHA256，启动 T_D 的唯一一次 780 步训练，并在启动前重验条件。',audit_sha256=hashlib.sha256(audit.read_bytes()).hexdigest(),automatic_retry=False,resume=False,calls=[dict(phase=n,command_bytes=len(c.encode())) for n,s,c in calls]),f,indent=2,ensure_ascii=False)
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
