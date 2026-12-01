"""Freeze a new pending request only; no server action or execution authority."""
from pathlib import Path
import copy,hashlib,json
R=Path(__file__).resolve().parent.parent
B=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1/r_c_final_preparation_v1'
V4=B/'provider_binding_revision_v4';O=B/'metadata_binding_revision_v5';F=O/'pending_request_v5'
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
oldp=V4/'pending_request_v4/NCP_R_C_FC780_execution_request_v4.json'
oldhash='d58395c9c0d886009ad35e065937eaa54e1fe236ff5127702096d3d0d777a95f'
assert rec(oldp)['sha256']==oldhash;old=json.loads(oldp.read_bytes())
A=V4/'post_training_failure_metadata_audit_v4';ap=A/'formal_failure_freeze_and_metadata_contract_receipt_v4.json';audit=json.loads(ap.read_bytes())
assert audit['status']=='PASS_FORMAL_V4_FAILURE_FREEZE_AND_BOUNDED_METADATA_CONTRACT_REVIEW' and audit['request_sha256']==oldhash and audit['optimizer_steps']==0
cpu=O/'CPU_actual_metadata_receipt_v1.json';ret=O/'CPU_retained_provider44_receipt_v1.json'
c=json.loads(cpu.read_bytes());r=json.loads(ret.read_bytes());assert c['status']==r['status']=='PASS' and c['tests']==9 and r['tests']==44
assert c['real_CUDA_calls']==r['real_CUDA_calls']==c['training_steps']==r['real_training_steps']==0
inventory=audit['provider_metadata'];extra=[]
for x in inventory:
 assert x['matches_wheel'] and not x['bound'];p=O/'actual_metadata_evidence_v1'/Path(x['path']).name
 assert (rec(p)['bytes'],rec(p)['sha256'])==(x['bytes'],x['sha256']);extra.append({k:x[k] for k in ('path','bytes','sha256')})
assert sorted(Path(r['path']).name for r in extra)==['METADATA','RECORD','WHEEL','top_level.txt']
q=copy.deepcopy(old);q['dependency_metadata']=extra
out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_R_C_FC780_metadatabound_o1g2ql_20261130_v5'
q['output']=out;q['control_paths']=[q['install_root']+'/'+n for n in ('NCP_R_C_FC780_execution_request_v5.json','R_C_authorization_once_v5.json','R_C_runtime_once_v5.json')]
for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):q['parent']['environment'][k]=out+'/'+k
installed=json.loads((A/'controls_and_process_receipt.json').read_bytes())['installed'];assert len(installed)==8
rr=old['reused_assets']+installed+audit['artifacts']+extra;q['reused_assets']=list({r['path']:{k:r[k] for k in ('path','bytes','sha256')} for r in rr}.values());assert len(q['reused_assets'])==1308
q['revision']=dict(version=5,supersedes_request_sha256=oldhash,all_prior_requests_must_not_execute=True,reason='Actual transformers metadata enumeration reads provider dist-info inside project; source-only closure did not include distribution metadata.',scope='Four exact immutable distribution metadata records only; source,loader,guard,scientific and resource contracts unchanged; fresh controls/output.',added_exact_metadata_bindings=extra,production_source_files_changed=False,scientific_settings_changed=False,original_loader_and_file_guard_unchanged=True,project_cache_permission_expansion=False,no_GPU_preflight_repetition=True)
q['evidence'].update(v4_failure_metadata_audit=rec(ap),CPU_actual_metadata=rec(cpu),CPU_retained_provider44=rec(ret),CPU_metadata_script=rec(O/'verify_actual_metadata_CPU_v1.py'),CPU_metadata_child=rec(O/'metadata_actual_guard_CPU_child_v1.py'))
q['readiness']=dict(status='LOCAL_CPU53_PASS_PENDING_FRESH_SERVER_REVALIDATION_INSTALL_AUDIT_AND_EXECUTION_AUTHORIZATION',current_server_rechecked_this_revision=False,existing_install_root=q['install_root'],reused_assets_to_rehash=1308,new_request_control_output_paths_require_fresh_absence_check=q['control_paths']+[out],required_group_free_bytes=20132659200,deadline_Beijing='2026-12-02 23:59',original_twenty_hour_group_bound_retained=True,prior_same_GPU_six_hour_reservation_retained=True,previous_failed_setup_times_not_erased=True,no_training_authorization=True)
q['qualification']='53 CPU contracts pass (44 retained plus9 real-metadata/production-guard cases). Actual remote Python3.10 scan function with bounded real distribution iterator; Linux native execution remains stubbed in provider tests. No actual full Mamba/transformers startup or CUDA/training qualification. Source and guard bytes unchanged. New request pending independent server readiness,non-overwrite installation,audit,and exact hash execution authorization.'
allowed={'dependency_metadata','reused_assets','output','control_paths','parent','revision','evidence','readiness','qualification'}
assert set(q)==set(old)|{'dependency_metadata'}
for k in old:
 if k not in allowed:assert q[k]==old[k],k
parent=copy.deepcopy(q['parent']);parent['environment']=old['parent']['environment'];assert parent==old['parent']
assert not q['execution_authorized'] and q['parent']['provider']==old['parent']['provider'] and q['bindings']==old['bindings']
assert q['counts']['optimizer_step']==780 and q['counts']['FC_forward']==780
F.mkdir(exist_ok=False);p=F/'NCP_R_C_FC780_execution_request_v5.json';save(p,q);qr=rec(p)
save(F/'request_difference_scope_v5.json',dict(old_request=rec(oldp),new_request=qr,added_exact_metadata_bindings=extra,unchanged_source_guard_loader_model_loss_order_initialization_limits=True,provider_first_six_unchanged=True,existing_failures_preserved=True,reused_assets=1308,source_Python_bindings=51,installation_authorized=False,execution_authorized=False))
save(F/'future_payload_sources_v5.json',dict(status='LOCAL_SINGLE_REQUEST_FROZEN_NO_TRANSPORT',files=[dict(local=str(p),remote=q['control_paths'][0],bytes=qr['bytes'],sha256=qr['sha256'])],files_count=1,new_directories=[],existing_install_root=q['install_root'],expected_existing_root_members=sorted(Path(r['path']).name for r in installed),reused_assets=q['reused_assets'],reused_asset_count=1308,paths_must_remain_absent=q['control_paths']+[out],server_operations=0,installation_authorized=False,training_authorized=False))
save(F/'P3_R_C_metadata_binding_v5_receipt.json',dict(status='P3_PASS_METADATA_ONLY_V5_REQUEST_FROZEN_NOT_EXECUTED',request=qr,CPU_tests=53,retained_tests=44,actual_metadata_cases=9,CPU_actual_metadata=rec(cpu),CPU_retained_provider=rec(ret),failure_audit=rec(ap),new_exact_metadata=extra,source_Python_bindings=51,reused_assets=1308,payload_files=1,new_directories=0,production_source_changed=False,scientific_settings_changed=False,cache_permission_expansion=False,server_operations=0,training_authorized=False,limitations=c['limits']))
print(json.dumps(dict(status='V5_REQUEST_FROZEN_NOT_EXECUTED',request=qr,CPU_tests=53,reused_assets=1308),ensure_ascii=False))
