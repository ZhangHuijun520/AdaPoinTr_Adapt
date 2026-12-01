"""Independent 28-file installation and T_C pairing audit; read-only."""
from pathlib import Path
import ast,base64,hashlib,json,shlex,subprocess,zlib,sys
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/t_c_pair_preparation_v1'
O=B/'post_installation_freeze_audit_v1';M=B/'transport_o1g2ql_v1/NCP_T_C_FC780_o1g2ql_install_mapping_v1.json'
MH='e5a52b21dd6b49294da1604b414c65f73885f8b6706c1f90a6442c1b3f167bea'
assert hashlib.sha256(M.read_bytes()).hexdigest()==MH;mapping=json.loads(M.read_bytes())
common='''import os,socket,json,hashlib,time,stat
from pathlib import Path
assert socket.gethostname()=='shu-common-25721452-notebook-o1g2ql-0' and os.getuid()==1000
def h(b):return hashlib.sha256(b).hexdigest()
def clean(p):
 p=Path(p);assert p.is_absolute() and not any(x.is_symlink() for x in (p,*p.parents)),str(p);return p
root=clean('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3');qp=clean(root/'NCP_T_C_FC780_execution_request_v1.json');qb=qp.read_bytes();assert h(qb)=='a696cca1cba3039dbc5b1622db65d53cf6555d49b8a708ffe35f55d71096b02e';q=json.loads(qb)
def exact(r):
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_size==r['bytes'];b=p.read_bytes();assert len(b)==r['bytes'] and h(b)==r['sha256'] and (s.st_ino,s.st_size,s.st_mtime_ns)==(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns);return b
'''
tree=common+'''
s=root.stat();assert root.is_dir() and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o755
old=[r for r in q['reused_assets'] if Path(r['path']).parent==root];assert len(old)==25
expected={Path(r['path']).name:r for r in old};expected[qp.name]=dict(path=str(qp),bytes=len(qb),sha256=h(qb));
for k in ('worker','K_C_freeze'):
 w=q['bindings'][k];assert Path(w['path']).parent==root;expected[Path(w['path']).name]=w
assert len(expected)==28 and {p.name for p in root.iterdir()}==set(expected)
rows=[]
for name,r in sorted(expected.items()):
 p=clean(r['path']);s=p.stat();assert p.is_file() and s.st_uid==1000 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644;b=exact(r);rows.append(dict(member=name,target=str(p),bytes=len(b),sha256=h(b),uid=1000,mode='0644'))
for p in q['control_paths'][1:]+[q['output']]:assert not os.path.lexists(clean(p)),p
assert not q['execution_authorized'] and (q['fold'],q['arm'],q['revision']['version'])==('C','T',1) and q['identity']['timm_version']==q['parent']['identity']['timm_version']=='1.0.27'
print(json.dumps(dict(status='PASS_FORMAL_T_C_EXACT28_INSTALL_TREE',request_sha256=h(qb),files=rows,directory=dict(path=str(root),uid=1000,mode='0755'),exact_tree=True,request=q,original_twenty_five_unchanged=True,absent_execution_paths=q['control_paths'][1:]+[q['output']],remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)))
'''
closure=common+'''
reuse={r['path']:r for r in q['reused_assets']};oldpath=str(root/'NCP_R_C_FC780_execution_request_v6.json');old=json.loads(exact(reuse[oldpath]));assert reuse[oldpath]['sha256']==q['revision']['paired_R_C_request_sha256']
assert {k:(old['bindings']['worker'] if k=='worker' else r) for k,r in q['bindings'].items() if k not in ('R_C_freeze','S_C_freeze','K_C_freeze')}==old['bindings'] and len(q['parent']['provider'])==6 and q['parent']['provider']==old['parent']['provider']
assert {Path(r['path']).name for r in q['dependency_metadata']}=={'METADATA','RECORD','WHEEL','top_level.txt'} and len(q['dependency_metadata'])==4
verified={}
for r in list(q['bindings'].values())+q['parent']['provider']+q['dependency_metadata']:exact(r);verified[r['path']]=r
sources={r['path']:r for r in q['reused_assets']+list(q['bindings'].values()) if r['path'].startswith(q['parent']['project']+'/') and Path(r['path']).suffix=='.py'};assert len(sources)==55 and all('__pycache__' not in Path(p).parts for p in sources)
for r in sources.values():exact(r);verified[r['path']]=r
for k in ('identity','lambda_band','lambda_NCP','checkpoint','chamfer','resources'):assert q[k]==old[k],k
assert q['counts']==dict(old['counts'],autograd_grad=10)
assert dict(q['parent'],environment=old['parent']['environment'])==old['parent']
import zipfile
with zipfile.ZipFile(q['parent']['provider'][3]['path']) as z:
 for r in q['dependency_metadata']:
  p=Path(r['path']);assert exact(r)==z.read(p.parent.name+'/'+p.name)
print(json.dumps(dict(status='PASS_METADATA4_AND_SOURCE55_FROZEN_CONTRACT',request_sha256=h(qb),verified_files=list(verified.values()),provider_Python_sources=4,provider_binary_index_unchanged=True,provider_wheel_index_unchanged=True,exact_source_bindings=55,loader_and_scientific_bindings_unchanged=True,cache_permission_expansion=False,remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0)))
'''
references=common+'''
idx=json.loads(exact(q['bindings']['reference_index']));m=json.loads(exact(q['bindings']['manifest']))
for f in ('C','D'):
 i=idx['folds'][f];fm=m['folds'][f];assert i['formal_freeze_pass'] and len(i['cases'])==315 and set(i['cases'])==set(fm['cases'])
 for c,r in i['cases'].items():assert r['fold']==f and r['role']=='train' and r['target_sha256']==fm['cases'][c]['target_sha256']
order=json.loads(exact(q['bindings']['order']));assert order['fold']=='C' and len(order['steps'])==len(order['batch_content_sha256_by_step'])==780
print(json.dumps(dict(status='PASS_REFERENCE630_AND_ORDER780',request_sha256=h(qb),reference_cases_C=315,reference_cases_D=315,order_steps=780)))
'''
pairing=common+'''
initial=json.loads(exact(q['bindings']['initial']));order=json.loads(exact(q['bindings']['order']))
rng=initial['starting_RNG_sha256'];keys=h(json.dumps(order['batch_content_sha256_by_step'],separators=(',',':')).encode())
reuse={r['sha256']:r for r in q['reused_assets']};pairs={}
for arm,status in [('R_C','PASS_FORMAL_R_C_V6_POST_TRAINING_FREEZE'),('S_C','PASS_FORMAL_S_C_POST_TRAINING_FREEZE'),('K_C','PASS_FORMAL_K_C_POST_TRAINING_FREEZE')]:
 b=exact(q['bindings'][arm+'_freeze']);p=json.loads(b);rr=p['results']
 assert p['status']==status and p['request_sha256']==q['revision']['paired_'+arm+'_request_sha256']
 assert rng==rr['initial_and_rng']['starting_rng_sha256'] and keys==rr['order_and_counts']['batch_content_keys_sha256']
 assert rr['order_and_counts']['steps']==780 and rr['outputs']['counts']==dict(q['counts'],autograd_grad=0 if arm=='R_C' else 10)
 if arm=='S_C':assert rr['R_C_pair']['R_C_request_sha256']==q['revision']['paired_R_C_request_sha256']
 if arm=='K_C':
  for k in ('R_C','S_C'):assert rr[k+'_pair']['prior_request_sha256']==q['revision']['paired_'+k+'_request_sha256']
 files=rr['outputs']['files'];assert len(files)==4
 for n,f in files.items():
  r=reuse[f['sha256']];assert Path(r['path']).name==n and r['bytes']==f['bytes'];exact(r)
 pairs[arm]=h(b)
print(json.dumps(dict(status='PASS_T_C_R_C_S_C_K_C_PAIRED_FREEZE',request_sha256=h(qb),pair_sha256=pairs,starting_rng_sha256=rng,batch_content_keys_sha256=keys,verified_prior_files=12,counts=q['counts'])))
'''
calls=[]
for name,code in [('twenty_eight_file_tree',tree),('provider_source_contract',closure),('reference_order_contract',references),('paired_freeze',pairing)]:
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
j=results['twenty_eight_file_tree'];local=Path(mapping['evidence']['request']['path']);q=j.pop('request');assert hashlib.sha256(local.read_bytes()).hexdigest()==j['request_sha256']==mapping['request_sha256'] and json.loads(local.read_bytes())==q
expected={r['path'].rsplit('/',1)[1]:r for r in mapping['reused_assets'] if r['path'].rsplit('/',1)[0]==mapping['existing_install_root']};assert len(expected)==25
assert len(mapping['files'])==3
for new in mapping['files']:
 assert new['member'] not in expected
 expected[new['member']]=dict(path=new['target'],bytes=new['bytes'],sha256=new['sha256'])
assert len(expected)==28 and sorted(expected)==mapping['expected_root_members_after_install']
assert j['absent_execution_paths']==q['control_paths'][1:]+[q['output']]
assert q['checkpoint_readback_paths']==mapping['checkpoint_readback_paths']==[q['output']+'/'+name for name in ('initial-FC-state.pth','ckpt-last.pth')]
w=Path(mapping['evidence']['worker']['path']);assert hashlib.sha256(w.read_bytes()).hexdigest()==q['bindings']['worker']['sha256']
cpu=json.loads(Path(mapping['evidence']['CPU']['path']).read_bytes());assert cpu['status']=='PASS' and cpu['worker_sha256']==q['bindings']['worker']['sha256'] and cpu['exact_joint_objective'] and cpu['positive_keep_gradient'] and cpu['positive_band_gradient']
assert hashlib.sha256(Path(mapping['evidence']['CPU']['path']).read_bytes()).hexdigest()==mapping['evidence']['CPU']['sha256']
ref=results['reference_order_contract'];assert ref['request_sha256']==j['request_sha256'] and (ref['reference_cases_C'],ref['reference_cases_D'],ref['order_steps'])==(315,315,780)
for r in j['files']:
 e=expected[r['member']];assert r['target']==e['path'] and (r['bytes'],r['sha256'])==(e['bytes'],e['sha256'])
assert {r['member'] for r in j['files']}==set(expected) and j['directory']['path']==mapping['existing_install_root']
cl=results['provider_source_contract'];assert cl['request_sha256']==j['request_sha256']
pair=results['paired_freeze']
assert pair['request_sha256']==j['request_sha256']
for arm in ('R_C','S_C','K_C'):
 r=mapping['evidence'][arm+'_freeze']
 assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==pair['pair_sha256'][arm]==r['sha256']
summary=dict(status='PASS_FORMAL_T_C_POST_INSTALLATION_FREEZE',request_sha256=j['request_sha256'],mapping_sha256=MH,files=j['files'],directory=j['directory'],exact_twenty_eight_file_tree=True,paired_freeze=pair,original_twenty_five_files_unchanged=True,exact_metadata_bindings=4,metadata_bytes_match_frozen_wheel=True,provider_Python_sources=4,provider_binary_and_wheel_indices_unchanged=True,exact_source_bindings=55,loader_model_counts_lambda_order_limits_unchanged=True,reference_cases_C=315,reference_cases_D=315,order_steps=780,absent_execution_paths=j['absent_execution_paths'],checkpoint_readback_paths=q['checkpoint_readback_paths'],validated_worker_matches_CPU_receipt=True,cache_permission_expansion=False,independent_local_mapping_and_request_match=True,remote_writes=0,model_imports=0,CUDA_calls=0,training_steps=0,training_execution_authorized=False,fresh_prelaunch_full1340_assets_resources_deadline_and_target_revalidation_required=True,limits='Installation byte freeze and bounded binding/source/reference closure only; actual dependency imports/nativeextension/CUDA/training not executed.',evidence_receipts=['twenty_eight_file_tree_receipt.json','provider_source_contract_receipt.json','reference_order_contract_receipt.json','paired_freeze_receipt.json'])
with (O/'formal_post_installation_freeze_receipt_v1.json').open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2)
print(json.dumps({k:summary[k] for k in ('status','request_sha256','exact_twenty_eight_file_tree','provider_Python_sources','exact_source_bindings','reference_cases_C','reference_cases_D','remote_writes','training_steps')}))
