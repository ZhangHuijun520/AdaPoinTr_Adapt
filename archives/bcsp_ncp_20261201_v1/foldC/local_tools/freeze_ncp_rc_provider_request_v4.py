"""Append exactly two provider bindings; preserve all source/science and old failures."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
V3=B/'source_only_revision_v3';O=B/'provider_binding_revision_v4';F=O/'pending_request_v4'
OLD='0fcf758bb16309a8c5924eb28ca468bdf106ca1a2157c31078db14febbfadbd8'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
oldpath=V3/'pending_request_v3/NCP_R_C_FC780_execution_request_v3.json';assert rec(oldpath)['sha256']==OLD
old=json.loads(oldpath.read_bytes());cpu=O/'CPU_actual_provider_receipt_v1.json';c=json.loads(cpu.read_bytes());assert c['status']=='PASS' and c['tests']==44 and c['actual_provider_guard_subprocesses']==8 and c['real_CUDA_calls']==c['real_training_steps']==0
ad=V3/'post_training_failure_provider_audit_v3';audit=ad/'formal_failure_and_complete_provider_review_receipt_v3.json';a=json.loads(audit.read_bytes());assert a['request_sha256']==OLD and a['training_updates']==0 and a['static_package_local_closure_complete']
graphp=ad/'provider_complete_static_import_closure_v3.json';graph=json.loads(graphp.read_bytes());assert len(graph['Python_modules'])==4 and len(graph['binary_modules'])==1 and not graph['dynamic_import_calls'] and not graph['unresolved_package_local_imports']
missing=sorted(graph['missing_exact_source_bindings'],key=lambda r:r['path']);assert sorted(r['relative'] for r in missing)==['_version.py','pointnet2_modules.py']
extra=[{k:r[k] for k in ('path','bytes','sha256')} for r in missing]
for r in c['source_evidence']:
 p=Path(r['path']);x=rec(p);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256'])
for k in ('worker','source_loader'):
 r=old['bindings'][k];p=V3/PurePosixPath(r['path']).name;x=rec(p);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256'])
q=copy.deepcopy(old);q['parent']['provider']+=extra
assert len(q['parent']['provider'])==6 and q['parent']['provider'][:4]==old['parent']['provider']
root=q['install_root'];out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_R_C_FC780_providerbound_o1g2ql_20261130_v4'
q['output']=out;q['control_paths']=[root+'/NCP_R_C_FC780_execution_request_v4.json',root+'/R_C_authorization_once_v4.json',root+'/R_C_runtime_once_v4.json']
for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):q['parent']['environment'][k]=out+'/'+k
installed=json.loads((ad/'controls_and_process_receipt.json').read_bytes());assert len(installed['installed'])==5
reuse=old['reused_assets']+installed['installed']+a['artifacts']+extra;q['reused_assets']=list({r['path']:{k:r[k] for k in ('path','bytes','sha256')} for r in reuse}.values());assert len(q['reused_assets'])==1299
q['evidence'].update(CPU_actual_four_provider_sources=rec(cpu),CPU_actual_provider_script=rec(O/'verify_provider_bindings_CPU_v1.py'),CPU_actual_provider_child=rec(O/'provider_real_sources_CPU_child_v1.py'),v3_failure_freeze_and_complete_provider_review=rec(audit),complete_provider_static_closure=rec(graphp))
q['readiness']=dict(status='LOCAL_ACTUAL_PROVIDER_CPU_P3_PASS_PENDING_FRESH_SERVER_REVALIDATION_SUPPLEMENTAL_INSTALL_AND_EXECUTION_AUTHORIZATION',current_server_rechecked_this_revision=False,existing_install_root=root,existing_root_files_at_failure_audit=5,new_request_control_output_paths_require_fresh_absence_check=q['control_paths']+[out],reused_assets_to_rehash=1299,required_group_free_bytes=20132659200,deadline_Beijing='2026-12-02 23:59',original_twenty_hour_group_bound_retained=True,prior_same_GPU_six_hour_reservation_retained=True,previous_failed_setup_times_not_erased=True,no_training_authorization=True)
q['revision']=dict(version=4,supersedes_request_sha256=OLD,old_consumed_v3_must_not_execute=True,all_prior_requests_must_not_execute=True,reason='Actual provider initializer imports pointnet2_modules and_version, both omitted from exact request source binding.',scope='Only appendboth existing immutableprovider source records; preserve original provider[0:4] order,all source files andsource-only loader; new controls/output for separate attempt.',added_provider_bindings=extra,provider_Python_sources=4,provider_native_extensions=1,actual_sources_match_existing_frozen_wheel=True,existing_install_root_reused_without_overwrite=True,fresh_control_paths=True,fresh_output_path=True,project_cache_permission_expansion=False,production_source_files_changed=False,scientific_settings_changed=False,original_loader_and_file_guard_unchanged=True,no_GPU_preflight_repetition=True)
q['qualification']='Provider-binding-onlyv4 request.44 artificialCPU contracts pass, including8 subprocesses executing allfour actual unchangedprovider Python files under real file guard; only nativeextension execution explicitly stubbed. Existing loader,worker,model,loss,lambda,FC780 order andlimits unchanged. No truePointNet2binary/CUDA/fullmodel ortraining qualification fromCPU. Pending fresh serverreadiness,separate non-overwrite single-request installation,audit andexact-hash singleexecution authorization; consumedv3 remains frozen andmust notexecute.'
protected=('identity','counts','mother_seed','refinement_seed','lambda_band','lambda_NCP','resources','checkpoint','chamfer','raw_reference_index','execution_policy','bindings','install_root')
for k in protected:assert q[k]==old[k],k
parent=copy.deepcopy(q['parent']);parent['provider']=old['parent']['provider'];parent['environment']=old['parent']['environment'];assert parent==old['parent']
assert q['parent']['provider'][2]==old['parent']['provider'][2] and q['parent']['provider'][3]==old['parent']['provider'][3]
assert not q['execution_authorized'] and q['identity']['timm_version']==q['parent']['identity']['timm_version']=='1.0.27'
F.mkdir(exist_ok=False);qp=F/'NCP_R_C_FC780_execution_request_v4.json';save(qp,q);qr=rec(qp)
py={}
def walk(x):
 if isinstance(x,dict):
  if all(k in x for k in ('path','bytes','sha256')):
   p=x['path']
   if isinstance(p,str) and p.startswith(q['parent']['project']+'/') and PurePosixPath(p).suffix=='.py':
    v={k:x[k] for k in ('path','bytes','sha256')}
    if p in py:assert py[p]==v
    py[p]=v
  else:
   for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(q);assert len(py)==51 and not any('__pycache__' in PurePosixPath(p).parts for p in py)
save(F/'exact_provider_python_scope_v4.json',dict(status='FOUR_EXISTING_PROVIDER_SOURCES_BOUND_NO_CODE_CHANGES',Python_sources=graph['Python_modules'],native_extension=graph['binary_modules'][0],new_exact_bindings=extra,original_provider_first_four_records_unchanged=True,source_only_bound_project_Python_sources=51,request=qr))
save(F/'future_payload_sources_v4.json',dict(status='LOCAL_V4_SINGLE_REQUEST_FROZEN_NO_TRANSPORT',files=[dict(local=str(qp),remote=q['control_paths'][0],bytes=qr['bytes'],sha256=qr['sha256'])],files_count=1,new_directories=[],existing_install_root=root,reused_assets=q['reused_assets'],reused_asset_count=1299,expected_existing_root_members=sorted(Path(r['path']).name for r in installed['installed']),paths_must_remain_absent=q['control_paths']+[out],installation_authorized=False,training_authorized=False,server_operations=0))
save(F/'P3_R_C_provider_binding_v4_receipt.json',dict(status='P3_PASS_EXACT_TWO_PROVIDER_BINDINGS_V4_REQUEST_FROZEN_NOT_EXECUTED',request=qr,superseded_consumed_v3_request=rec(oldpath),CPU=rec(cpu),CPU_script=rec(O/'verify_provider_bindings_CPU_v1.py'),CPU_child=rec(O/'provider_real_sources_CPU_child_v1.py'),CPU_tests=44,retained_contracts=34,actual_provider_contracts=10,actual_provider_guard_subprocesses=8,actual_four_provider_sources_unchanged=True,native_extension_execution_stubbed=True,source_only_Python_sources=51,new_provider_binding_records=extra,original_provider_first_four_records_unchanged=True,production_source_files_modified=False,worker_loader_and_scientific_bindings_unchanged=True,counts_lambda_order_reference_and_resource_limits_unchanged=True,previous_failure_audit=rec(audit),provider_static_closure=rec(graphp),payload_files=1,new_directories=0,reused_assets=1299,readiness=q['readiness'],real_CUDA_calls=0,real_training_steps=0,real_weights_loaded=0,real_case_arrays_loaded=0,server_operations=0,installation=False,execution=False,limitations=c['limits'],next='Prepare single-request supplemental transport and non-overwrite mapping; servercondition revalidation,installation/formal audit and singletrainingexecution remain separately authorized.'))
save(F/'request_difference_scope_v4.json',dict(old_request=rec(oldpath),new_request=qr,added_scientific_settings=[],added_exact_source_records=extra,parent_changed_only=['provider appendtwo records','environment five fresh output cache paths'],changed_control_paths=q['control_paths'],changed_output=out,bindings_unchanged=True,worker_and_source_loader_source_bytes_unchanged=True,old_failures_preserved=True,no_cache_wildcard=True))
assert rec(oldpath)['sha256']==OLD and rec(qp)['sha256']==qr['sha256']
print(json.dumps(dict(status='V4_REQUEST_FROZEN_PENDING_SEPARATE_INSTALL_AND_EXECUTION',request=qr,CPU_tests=44,actual_provider_guard_subprocesses=8,payload_files=1,new_directories=0,reused_assets=1299,bound_project_Python_sources=51),ensure_ascii=False))
