"""Freeze source-only adaptation P3 and fresh R_C request; no server operations."""
from pathlib import Path,PurePosixPath
import ast,copy,hashlib,json
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
V=B/'timm_binding_revision_v2';O=B/'source_only_revision_v3';F=O/'pending_request_v3'
OLD='e914fdcaefe2d8e0dcffd60599ad26f4343da88731b7acf17f73f88b2bf55277'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,v):
 with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
oldpath=V/'pending_request_v2/NCP_R_C_FC780_execution_request_v2.json';assert rec(oldpath)['sha256']==OLD
old=json.loads(oldpath.read_bytes());cpu=O/'CPU_source_only_receipt_v1.json';c=json.loads(cpu.read_bytes());assert c['status']=='PASS' and c['tests']==34 and c['real_file_guard_subprocesses']==10 and c['real_training_steps']==c['CUDA_calls']==0
for r in c['source_hashes']:
 x=rec(Path(r['path']));assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256'])
failure_dir=V/'post_training_failure_freeze_audit_v2';failure=failure_dir/'formal_failure_freeze_and_import_review_receipt_v2.json';fr=json.loads(failure.read_bytes())
assert fr['status']=='PASS_FORMAL_FAILED_START_FREEZE_AND_BOUNDED_CAUSE_REVIEW_NOT_TRAINING_ADMISSION' and fr['request_sha256']==OLD and fr['training_updates']==0
installed=json.loads((failure_dir/'installed_processes_receipt.json').read_bytes());assert len(installed['files'])==25
q=copy.deepcopy(old);root='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_sourceonly_o1g2ql_20261130_v3';out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_R_C_FC780_sourceonly_o1g2ql_20261130_v3'
F.mkdir(exist_ok=False);payload=[]
def mapped(p):
 r=rec(p);r['path']=root+'/'+p.name;payload.append(dict(local=str(p),remote=r['path'],bytes=r['bytes'],sha256=r['sha256']));return r
q['bindings']['worker']=mapped(O/'ncp_R_C_training_entry_v3.py');q['bindings']['source_loader']=mapped(O/'ncp_source_only_project_imports_v1.py')
q['install_root']=root;q['output']=out
q['control_paths']=[root+'/NCP_R_C_FC780_execution_request_v3.json',root+'/R_C_authorization_once_v3.json',root+'/R_C_runtime_once_v3.json']
for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):q['parent']['environment'][k]=out+'/'+k
reuse=old['reused_assets']+installed['files']+fr['failure_artifacts']
reuse=[{k:r[k] for k in ('path','bytes','sha256')} for r in reuse];q['reused_assets']=list({r['path']:r for r in reuse}.values());assert len(q['reused_assets'])==1290
q['evidence'].update(CPU_source_only=rec(cpu),CPU_source_only_script=rec(O/'verify_source_only_CPU_v1.py'),CPU_source_only_child=rec(O/'source_only_guard_CPU_child_v1.py'),previous_failed_start_freeze=rec(failure))
q['readiness']=dict(status='LOCAL_SOURCE_ONLY_CPU_P3_PASS_PENDING_FRESH_SERVER_REVALIDATION_NEW_INSTALLATION_AND_EXECUTION_AUTHORIZATION',current_server_rechecked_this_revision=False,current_device_identity_inherited_from_frozen_failure_audit=True,fresh_target_paths_required=[root]+q['control_paths']+[out],reused_assets_to_rehash=1290,required_group_free_bytes=20132659200,deadline_Beijing='2026-12-02 23:59',prior_same_GPU_six_hour_reservation_retained=True,no_training_authorization=True)
q['revision']=dict(version=3,supersedes_request_sha256=OLD,old_request_must_not_execute=True,prior_v1_request_must_not_execute=True,reason='SourceFileLoader bytecode read probes conflicted with exact active project-read guard even under -B.',scope='Only isolated hashed-source loader plus worker bootstrap/lifecycle adaptation. Cover dedicated source load, original finite model imports and provider Python imports; environment/binary importers unchanged.',fresh_install_root=True,fresh_control_paths=True,fresh_output_path=True,cache_directory_permissions_added=False,project_file_guard_AST_unchanged=True,scientific_training_functions_AST_unchanged=True,original_finite_project_restrictions_preserved=True,old_failure_and_authorization_evidence_preserved=True,no_GPU_preflight_repetition=True)
q['qualification']='Source-only v3 local implementation and34 artificial CPU contracts pass, including10 subprocesses with the actual project file guard continuously active. No real full-Mamba/provider binary import, CUDA or training was performed. Request is pending fresh server readiness, separate non-overwrite installation, installation audit and exact-hash single execution authorization; consumedv2 must not execute.'
# Scientific and authorization guards are byte-for-byte equivalent as function AST.
a=ast.parse((B/'ncp_R_C_training_entry_v1.py').read_bytes());z=ast.parse((O/'ncp_R_C_training_entry_v3.py').read_bytes())
protected_functions=('run','authorize','validate','group_feasible','project_file_guard')
for name in protected_functions:
 x=next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name==name);y=next(n for n in z.body if isinstance(n,ast.FunctionDef) and n.name==name);assert ast.dump(x)==ast.dump(y)
for k,r in old['bindings'].items():
 if k!='worker':assert q['bindings'][k]==r
for k in ('identity','counts','mother_seed','refinement_seed','lambda_band','lambda_NCP','resources','checkpoint','chamfer','raw_reference_index','execution_policy'):
 assert q[k]==old[k],k
p=copy.deepcopy(q['parent']);p['environment']=old['parent']['environment'];assert p==old['parent']
assert q['identity']['timm_version']==q['parent']['identity']['timm_version']=='1.0.27' and not q['execution_authorized']
for r in payload:ast.parse(Path(r['local']).read_bytes())
qp=F/'NCP_R_C_FC780_execution_request_v3.json';save(qp,q);qr=rec(qp);payload.append(dict(local=str(qp),remote=q['control_paths'][0],bytes=qr['bytes'],sha256=qr['sha256']))
assert len(payload)==3 and len({r['remote'] for r in payload})==3
# Derive source-only scope from exact POSIX metadata; no remote file reads here.
py={}
def walk(x):
 if isinstance(x,dict):
  if all(k in x for k in ('path','bytes','sha256')):
   p=x['path']
   if isinstance(p,str) and p.startswith(q['parent']['project']+'/') and PurePosixPath(p).suffix=='.py':
    if p in py:assert py[p]=={k:x[k] for k in ('path','bytes','sha256')}
    py[p]={k:x[k] for k in ('path','bytes','sha256')}
  else:
   for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(q);assert all('__pycache__' not in PurePosixPath(p).parts for p in py)
save(F/'source_only_python_binding_scope_v3.json',dict(status='EXACT_REQUEST_DERIVED_SOURCE_SCOPE_NOT_PERMISSION_EXPANSION',files=list(py.values()),source_count=len(py),project=q['parent']['project'],cache_files_included=0,environment_sources_intercepted=0))
save(F/'future_payload_sources_v3.json',dict(status='LOCAL_V3_PAYLOAD_FROZEN_NO_TRANSPORT_OR_INSTALLATION',files=payload,files_count=3,new_directories=[root],reused_assets=q['reused_assets'],reused_asset_count=1290,paths_must_remain_absent=[root]+q['control_paths']+[out],installation_authorized=False,training_authorized=False,server_operations=0))
save(F/'P3_R_C_source_only_revision_v3_receipt.json',dict(status='P3_PASS_ISOLATED_SOURCE_ONLY_LOADING_V3_REQUEST_FROZEN_NOT_EXECUTED',request=qr,superseded_consumed_request=rec(oldpath),CPU=rec(cpu),CPU_script=rec(O/'verify_source_only_CPU_v1.py'),CPU_child=rec(O/'source_only_guard_CPU_child_v1.py'),CPU_tests=34,real_guard_subprocesses=10,CPU_group_breakdown=dict(existing_FC_data=15,native_version_reader=8,source_guard_composition=11),new_sources=[rec(O/'ncp_R_C_training_entry_v3.py'),rec(O/'ncp_source_only_project_imports_v1.py')],source_only_bound_Python_files=len(py),original_failure_audit=rec(failure),protected_functions_AST_unchanged=list(protected_functions),all_other_source_bindings_unchanged=True,identity_counts_lambda_optimizer_batch_order_reference_unchanged=True,only_environment_output_cache_paths_rebound=True,new_payload_files=3,new_directories=1,reused_assets=1290,readiness=q['readiness'],real_model_imports=0,real_weights_loaded=0,real_case_arrays_loaded=0,real_CUDA_calls=0,real_training_steps=0,server_operations=0,installation=False,execution=False,limitations=c['limits'],next='Only bounded readonly device/assets/new-target readiness, then freeze3-file minimal transport and non-overwrite mapping; installation and exact-hash single training execution remain separately authorized.'))
save(F/'revision_scope_diff_v3.json',dict(previous_request=rec(oldpath),new_request=qr,changed_source_bindings=['worker'],new_source_binding='source_loader',scientific_functions_AST_unchanged=list(protected_functions),unchanged_scientific_fields=['identity','counts','lambda_band','lambda_NCP','checkpoint','chamfer','resources','all previous bindings except worker'],new_install_root=root,new_control_paths=q['control_paths'],new_output=out,parent_changed_only=['environment.TMPDIR','environment.XDG_CACHE_HOME','environment.MPLCONFIGDIR','environment.TRITON_CACHE_DIR','environment.HF_HOME'],old_failure_not_repaired_or_retried=True,cache_permission_expansion=False))
assert rec(oldpath)['sha256']==OLD and rec(qp)['sha256']==qr['sha256']
print(json.dumps(dict(status='V3_REQUEST_FROZEN_PENDING_FRESH_READINESS_INSTALL_AND_EXECUTION',request=qr,CPU_tests=34,guard_subprocesses=10,payload_files=3,new_directories=1,reused_assets=1290,bound_project_Python_sources=len(py)),ensure_ascii=False))
