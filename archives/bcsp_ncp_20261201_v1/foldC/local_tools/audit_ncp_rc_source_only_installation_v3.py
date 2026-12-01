"""Independent3-file install freeze plus bounded binding/scientific-contract closure."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1/source_only_revision_v3'
O=B/'post_installation_freeze_audit_v3';M=B/'transport_o1g2ql_v3/NCP_R_C_FC780_sourceonly_o1g2ql_install_mapping_v3.json'
MH='061482227de923e2db1ff653138af82fd9b6f0b5cb4188a3c4cdfc65cf6c8226'
assert hashlib.sha256(M.read_bytes()).hexdigest()==MH;mapping=json.loads(M.read_bytes())
common='''import os,socket,json,hashlib,time,stat,ast
from pathlib import Path
t=time.monotonic();assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3');qp=root/'NCP_R_C_FC780_execution_request_v3.json';qb=qp.read_bytes();assert h(qb)=='0fcf758bb16309a8c5924eb28ca468bdf106ca1a2157c31078db14febbfadbd8';q=json.loads(qb)
def exact(r):
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];b=p.read_bytes();assert len(b)==r['bytes'] and h(b)==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns);return b
'''
tree=common+'''
s=root.stat();assert root.is_dir() and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o755
b=clean('/home/jovyan/NCP_R_C_FC780_sourceonly_o1g2ql_transport_v3.tar.gz.members.json').read_bytes();assert h(b)=='8b30dd1a13edc7830da74f89dc801a9a54353101d3b664f4bf1b69237707e6aa';inv=json.loads(b);e={r['member']:r for r in inv['members']};assert len(e)==len(inv['members'])==3
got=list(root.iterdir());assert len(got)==3 and {p.name for p in got}==set(e)
rows=[]
for n,r in sorted(e.items()):
 p=clean(root/n);s=p.stat();assert p.is_file() and s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644;b=exact(dict(r,path=str(p)));rows.append(dict(member=n,target=str(p),bytes=len(b),sha256=h(b),uid=1000,mode='0644'))
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p)),p
assert not q['execution_authorized'] and q['identity']['timm_version']==q['parent']['identity']['timm_version']=='1.0.27'
assert q['bindings']['worker']['path']==str(root/'ncp_R_C_training_entry_v3.py') and q['bindings']['source_loader']['path']==str(root/'ncp_source_only_project_imports_v1.py')
print(json.dumps(dict(status='PASS_FORMAL_EXACT3_SOURCE_ONLY_INSTALLATION_FREEZE',request_sha256=h(qb),files=rows,directories=[dict(path=str(root),uid=1000,mode='0755')],exact_tree=True,request=q,absent_execution_paths=q['control_paths'][1:]+[q['output']],seconds=time.monotonic()-t,remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)))
'''
closure=common+'''
rr=list(q['bindings'].values())+q['reused_assets'];py={r['path']:r for r in rr if r['path'].startswith(q['parent']['project']+'/') and Path(r['path']).suffix=='.py'};assert len(py)==49 and all('__pycache__' not in Path(p).parts for p in py)
verified={}
for r in list(q['bindings'].values())+list(py.values()):exact(r);verified[r['path']]=r
oldroot=Path(q['bindings']['gate']['path']).parent;oldfiles=[r for r in q['reused_assets'] if Path(r['path']).parent==oldroot];assert len(oldfiles)==25
for r in oldfiles:exact(r);verified[r['path']]=r
old=json.loads((oldroot/'NCP_R_C_FC780_execution_request_v2.json').read_bytes());fail=[r for r in q['reused_assets'] if Path(r['path']).parent==Path(old['output'])];assert len(fail)==2
for r in fail:exact(r);verified[r['path']]=r
for name in ('run','authorize','validate','group_feasible','project_file_guard'):
 a=ast.parse(exact(q['bindings']['worker']));z=ast.parse((oldroot/'ncp_R_C_training_entry_v1.py').read_bytes());fa=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name);fz=next(n for n in z.body if isinstance(n,ast.FunctionDef) and n.name==name);assert ast.dump(fa)==ast.dump(fz)
for k in ('identity','counts','lambda_band','lambda_NCP','checkpoint','chamfer','resources'):assert q[k]==old[k],k
idx=json.loads(exact(q['bindings']['reference_index']));m=json.loads(exact(q['bindings']['manifest']))
for f in ('C','D'):
 i=idx['folds'][f];fm=m['folds'][f];assert i['formal_freeze_pass'] and len(i['cases'])==315 and set(i['cases'])==set(fm['cases'])
 for c,r in i['cases'].items():assert r['fold']==f and r['role']=='train' and r['target_sha256']==fm['cases'][c]['target_sha256']
order=json.loads(exact(q['bindings']['order']));assert order['fold']=='C' and len(order['steps'])==len(order['batch_content_sha256_by_step'])==780
print(json.dumps(dict(status='PASS_SOURCE49_AND_FROZEN_CONTRACT_CLOSURE',request_sha256=h(qb),verified_files=list(verified.values()),source_only_Python_sources=49,original25_and_two_failure_artifacts_unchanged=True,scientific_functions_AST_unchanged=True,model_counts_lambdas_resources_unchanged=True,reference_cases_C=315,reference_cases_D=315,training_order_steps=780,cache_permissions_added=False,remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)))
'''
calls=[]
for name,code in [('exact3_tree',tree),('source_contract_closure',closure)]:
 ast.parse(code);blob=base64.b85encode(zlib.compress(code.encode(),9)).decode();cmd=shlex.join(['/usr/bin/python3','-I','-S','-B','-c','import base64,zlib;exec(zlib.decompress(base64.b85decode('+repr(blob)+')))']);assert len(cmd.encode())<=2048,(name,len(cmd.encode()));calls.append((name,code,cmd))
if '--static-only' in sys.argv:
 print(json.dumps(dict(status='STATIC_PASS',calls=[dict(phase=n,bytes=len(c.encode())) for n,s,c in calls])));raise SystemExit(0)
O.mkdir(exist_ok=False);results={}
for name,code,cmd in calls:
 (O/(name+'_readonly_source.py')).write_text(code,encoding='utf-8');x=subprocess.run(['wsl.exe','-d','Ubuntu-20.04','--exec','/home/zhj/.local/bin/hpc5000','exec','--timeout','45','--',cmd],capture_output=True,timeout=55)
 for k,b in [('stdout',x.stdout),('stderr',x.stderr)]:
  with (O/(name+'_'+k+'.bin')).open('xb') as f:f.write(b)
 if x.returncode:raise RuntimeError(x.stdout.decode('utf-8','replace')+'\n'+x.stderr.decode('utf-8','replace'))
 j=json.loads(next(l for l in x.stdout.decode().splitlines() if l.startswith('{')));results[name]=j
 with (O/(name+'_receipt.json')).open('x',encoding='utf-8') as f:json.dump(j,f,indent=2)
 print(name,j['status'])
j=results['exact3_tree'];expected={r['target']:r for r in mapping['files']};assert len(j['files'])==3 and {r['target'] for r in j['files']}==set(expected)
for r in j['files']:assert all(r[k]==expected[r['target']][k] for k in ('member','bytes','sha256'))
assert [r['path'] for r in j['directories']]==mapping['directories_to_create']
lp=Path(mapping['evidence']['request']['path']);localq=json.loads(lp.read_bytes());assert hashlib.sha256(lp.read_bytes()).hexdigest()==j['request_sha256']==mapping['request_sha256'] and localq==j.pop('request')
cl=results['source_contract_closure'];assert cl['request_sha256']==j['request_sha256']
summary=dict(status='PASS_FORMAL_V3_SOURCE_ONLY_POST_INSTALLATION_FREEZE',request_sha256=j['request_sha256'],mapping_sha256=MH,files=j['files'],directories=j['directories'],exact_tree=True,source_only_Python_sources=49,reference_cases_C=315,reference_cases_D=315,training_order_steps=780,source_loader_binding=localq['bindings']['source_loader'],worker_binding=localq['bindings']['worker'],original25_and_two_failure_artifacts_unchanged=True,scientific_functions_and_guard_AST_unchanged=True,model_counts_lambdas_resources_unchanged=True,absent_execution_paths=j['absent_execution_paths'],bytecode_permissions_added=False,independent_local_mapping_and_request_match=True,remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0,training_execution_authorized=False,fresh_prelaunch_full_assets_resources_and_deadline_revalidation_required=True,full1290_asset_rehash_not_repeated_in_this_installation_audit=True,limits='Byte-level installation and bounded source/reference-contract closure audit only; no runtime import, CUDA or training qualification.',evidence_receipts=['exact3_tree_receipt.json','source_contract_closure_receipt.json'])
with (O/'formal_post_installation_freeze_receipt_v3.json').open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2)
print(json.dumps({k:summary[k] for k in ('status','request_sha256','exact_tree','source_only_Python_sources','reference_cases_C','reference_cases_D','remote_writes','training_steps')}))
