"""Field-only request revision, preserving installed source/science bytes and old request."""
from pathlib import Path,PurePosixPath
import ast,copy,hashlib,importlib.util,json
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
O=B/'timm_binding_revision_v2';F=O/'pending_request_v2'
OLD='b6f1220a7dd5b8d194a1180e98307c04d085c70c92330a762c9a22c3f6b1d2b2'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
oldpath=B/'pending_request_v1/NCP_R_C_FC780_execution_request_v1.json';assert rec(oldpath)['sha256']==OLD
old=json.loads(oldpath.read_bytes());cpu=O/'CPU_native_version_reader_receipt_v2.json';j=json.loads(cpu.read_bytes());assert j['status']=='PASS' and j['tests']==8 and j['actual_prepare_models_function_AST_unchanged'] is True and j['version_reader_stubbed'] is False
test=O/'verify_native_version_reader_CPU_v1.py';ast.parse(test.read_bytes())
s=importlib.util.spec_from_file_location('ncp_timm_request_revision_contract',test);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
audit=B/'post_installation_freeze_audit_v1/formal_post_installation_freeze_receipt_v1.json';ar=json.loads(audit.read_bytes());assert ar['status']=='PASS_FORMAL_R_C_POST_INSTALLATION_BYTE_FREEZE' and ar['request_sha256']==OLD
observation=B/'timm_binding_readonly_investigation_v1/field_binding_investigation_receipt_v1.json';ob=json.loads(observation.read_bytes());assert ob['timm_metadata']['version']=='1.0.27'
q=m.corrected(old);m.check_binding(q)
root=PurePosixPath(old['install_root'])
q['control_paths']=[str(root/'NCP_R_C_FC780_execution_request_v2.json'),str(root/'R_C_authorization_once_v2.json'),str(root/'R_C_runtime_once_v2.json')]
q['evidence']=dict(old['evidence'],CPU_native_version_reader=rec(cpu),CPU_native_version_reader_script=rec(test),installation22_freeze=rec(audit),timm_binding_investigation=rec(observation))
q['readiness']=dict(status='INSTALLED22_BYTE_FREEZE_PASS_PENDING_SUPPLEMENTAL_REQUEST_INSTALL_AND_FRESH_EXECUTION_REVALIDATION',installed22_audit=rec(audit),prior_group_readiness=old['readiness']['evidence'],timm_field_evidence=rec(observation),current_server_rechecked_this_revision=False,install_root_already_exists=True,new_request_authorization_runtime_targets_require_fresh_absence_check=True,output_unchanged_requires_fresh_absence_check=True,identity_GPU_reused_assets_storage_deadline_must_be_rechecked_before_execution=True,same_GPU_reservation_previously_explicitly_confirmed=True,no_training_authorization=True)
q['qualification']='Field-only v2 request: timm_version1.0.27 added to top-level/parent identity. Unchanged native prepare_models version reader passes8 targeted artificial CPU contracts through its version assertion, stopping before real CUDA. Prior15 FC/data contracts remain evidence for unchanged source/science only. Actual model imports/training not executed. New supplemental request installation and separate full-hash execution authorization required; v1 must not execute.'
q['revision']=dict(version=2,supersedes_request_sha256=OLD,old_request_must_not_execute=True,reason='Missing timm_version in narrower numerical-admission identity reused as full-model identity',field_changes={'identity.timm_version':'1.0.27','parent.identity.timm_version':'1.0.27'},control_paths_are_fresh=True,training_output_path_unchanged_and_still_requires_absence=True,installed_source_bytes_unchanged=True,no_model_environment_or_scientific_contract_changes=True,no_GPU_preflight_repetition=True)
# Independent full old/new comparison: only version fields and control/evidence metadata may differ.
allowed={'identity','parent','control_paths','evidence','readiness','qualification'}
for k,v in old.items():
 if k not in allowed:assert q[k]==v,k
top=copy.deepcopy(q['identity']);parent=copy.deepcopy(q['parent']);del top['timm_version'];del parent['identity']['timm_version']
assert top==old['identity'] and parent==old['parent']
assert q['bindings']==old['bindings'] and q['reused_assets']==old['reused_assets'] and q['output']==old['output']
assert q['counts']==old['counts'] and q['execution_authorized'] is False
unchanged=[]
for k,r in q['bindings'].items():
 p=B/'payload_v1'/PurePosixPath(r['path']).name;x=rec(p);assert (x['bytes'],x['sha256'])==(r['bytes'],r['sha256']);unchanged.append(dict(binding=k,**x))
F.mkdir(exist_ok=False);qp=F/'NCP_R_C_FC780_execution_request_v2.json';save(qp,q);qr=rec(qp)
installed=[dict(path=r['target'],bytes=r['bytes'],sha256=r['sha256']) for r in ar['files']]
reuse=list({r['path']:r for r in q['reused_assets']+installed}.values());assert len(reuse)==1285
sources=dict(status='LOCAL_V2_REQUEST_FROZEN_NO_TRANSPORT_YET',files=[dict(local=str(qp),remote=q['control_paths'][0],bytes=qr['bytes'],sha256=qr['sha256'])],files_count=1,new_directories=[],existing_install_root=q['install_root'],reused_assets=reuse,reused_asset_count=1285,paths_must_remain_absent=q['control_paths']+[q['output']],source_bytes_unchanged=True,installation_authorized=False,training_authorized=False,server_writes=0)
save(F/'future_payload_sources_v2.json',sources)
save(F/'request_diff_scope_v2.json',dict(previous_request=rec(oldpath),new_request=qr,allowed_substantive_changes=q['revision']['field_changes'],control_paths_before=old['control_paths'],control_paths_after=q['control_paths'],metadata_changes=['revision','evidence','readiness','qualification'],scientific_contract_exactly_unchanged=True,bindings_exactly_unchanged=True,original1263_reused_assets_exactly_unchanged=True,output_exactly_unchanged=True,all21_installed_payload_bindings_locally_rehashed=unchanged,old_request_unchanged=rec(oldpath)['sha256']==OLD))
save(F/'P3_R_C_timm_binding_revision_v2_receipt.json',dict(status='P3_PASS_TIMM_FIELD_ONLY_V2_REQUEST_FROZEN_NOT_EXECUTED',request=qr,superseded_request=rec(oldpath),CPU=rec(cpu),CPU_script=rec(test),CPU_tests=8,prior_FC_data_CPU=old['evidence']['CPU'],prior_FC_data_CPU_tests=15,prior15_not_rerun_because_production_sources_unchanged=True,installation22_audit=rec(audit),field_investigation=rec(observation),all_scientific_parameters_unchanged=True,source_bytes_unchanged=True,new_payload_files=1,new_directories=0,reused_installation_assets=1285,counts=q['counts'],version_reader_execution='Unchanged actual prepare_models AST and assertion, with only I/O/environment imports stubbed; stops before real CUDA availability gate',real_CUDA_calls=0,real_training_steps=0,remote_operations=0,installation=False,execution=False,limitation='CPU field-reader regression does not qualify actual dependency imports, full-model construction, CUDA execution or scientific effectiveness.',next='Freeze one-request supplemental transport and non-overwrite mapping; separately authorize upload verification/installation/formal audit and exact-hash single training execution. Do not execute v1.'))
assert rec(oldpath)['sha256']==OLD and qr['sha256']==rec(qp)['sha256']
print(json.dumps(dict(status='V2_REQUEST_FROZEN_PENDING_SEPARATE_INSTALL_AND_EXECUTION',request=qr,CPU_tests=8,new_payload_files=1,new_directories=0,reused_assets=1285,old_request_must_not_execute=True),ensure_ascii=False))
