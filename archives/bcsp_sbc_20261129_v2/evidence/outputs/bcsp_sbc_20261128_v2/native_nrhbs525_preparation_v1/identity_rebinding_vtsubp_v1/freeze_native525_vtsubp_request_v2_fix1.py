"""Accepted device-deviation metadata rebind; no installation/CUDA/prediction."""
from pathlib import Path
from datetime import datetime
import copy,hashlib,importlib.util,json
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 if n=='accepted_cross_device_protocol_amendment_v1.json' and (HERE/n).exists():
  assert load(HERE/n)==v;return
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def module(p):
 s=importlib.util.spec_from_file_location('Native525_rebinding_metadata_CPU',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 for index in (BASE/'Native525_request_evidence_sha256_index_v1.json',HERE/'rebinding_review_evidence_sha256_index_v1.json'):
  for r in load(index)['files']:assert rec(Path(r['path']))==r
 oldpath=BASE/'SBC_NRHBS_D_native525_execution_request_mt93wz_v1.json';old=load(oldpath)
 assert rec(oldpath)['sha256']=='6314c57107e9df25b4956ab6fee3ee1e842f655b133953ec5033c96674d135a1'
 draft=load(HERE/'Native525_vtsubp_rebinding_candidate_NOT_EXECUTABLE_v1.json');ready=load(HERE/'accepted_rebinding_current_readiness_v1.json');assets=load(HERE/'assets_readonly_v1/asset_verification_receipt_v1.json')
 assert ready['status']=='VTSUBP_ACCEPTED_DEVIATION_REBINDING_RESOURCE_TARGET_SNAPSHOT_PASS' and ready['all_targets_absent'] and ready['gpu'][0]==draft['identity']['gpu_uuid'] and ready['gpu'][2]==draft['identity']['driver_version']
 assert assets['reused_files_hashed']==168 and assets['server_writes']==assets['model_calls']==0
 refs=load(HERE/'assets_readonly_v1/verified168_manifest_v1.json');assert refs=={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in old['reused_assets']}
 assert hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(',',':')).encode()).hexdigest()==assets['manifest_sha256']
 assert ready['disk_free_bytes']>=old['group_budget']['resource_budget']['conservative_total_remaining_storage_bytes']
 assert datetime.fromisoformat(ready['utc']).timestamp()+old['group_budget']['time_budget']['total_remaining_phase_seconds']<=datetime.fromisoformat(old['group_budget']['time_budget']['hard_deadline_UTC']).timestamp()
 user_text='明确接受五臂统一在当前GPU预测，并披露跨设备限制及原同GPU条件未满足'
 save('accepted_cross_device_protocol_amendment_v1.json',dict(status='EXPLICIT_USER_ACCEPTED_DEVICE_DEVIATION_NOT_EXECUTION_AUTHORIZATION',user_statement=user_text,user_local_date='2026-11-29',
  original_request=rec(oldpath),original_training_device=old['identity'],accepted_inference_device=draft['identity'],
  original_rule_source='outputs/BCSP-SBC_阶段隔离分区带域覆盖监督_正式实验计划_2026-11-28_v2.md:285',original_rule='同一GPU贯穿四臂正式训练与五臂预测',
  original_training_to_inference_same_GPU_criterion_met=False,all_five_predictions_must_share_current_GPU_driver=True,
  scientific_configuration_weights_case_order_and525_budget_unchanged=True,resource_thresholds_and_deadline_unchanged=True,
  N_historical_and_common_Q_identity_and_scoring_risk_gates_unchanged=True,no_tolerance_relaxation=True,no_extra_forward_or_warmup=True,
  previous_CUDA_evidence_not_new_device_admission=True,original_training_audits_unchanged=True,
  inference_result_under_accepted_amendment_not_original_same_GPU_PASS=True,old_request_must_not_be_installed_or_executed=True,
  installation_authorized=False,prediction_execution_authorized=False,server_writes=0,model_calls=0))
 amendment=rec(HERE/'accepted_cross_device_protocol_amendment_v1.json');q=copy.deepcopy(draft)
 q.pop('cross_device_protocol_hold');q['status']='LOCAL_ACCEPTED_REBINDING_CANDIDATE_NOT_EXECUTABLE';q['execution_authorized']=False
 q['cross_device_protocol_deviation']=dict(accepted=True,user_statement=user_text,acceptance_evidence=amendment,
  original_training_to_inference_same_GPU_criterion_met=False,all_five_predictions_on_current_GPU_required=True,
  previous_CUDA_evidence_not_new_device_admission=True,no_extra_calls_or_tolerance_changes=True,
  original_training_audits_unchanged=True,old_request_not_to_be_executed=True,installation_and_execution_still_separately_authorized=True)
 scope=load(HERE/'SBC_NRHBS_D_native525_scope_v3_draft.json');scopeold=load(BASE/'SBC_NRHBS_D_native525_scope_v2.json')
 scope['status']='SBC_NATIVE525_SCOPE_V3_DEVICE_REBOUND_WITH_EXPLICIT_PROTOCOL_DEVIATION';scope['accepted_device_deviation']=copy.deepcopy(q['cross_device_protocol_deviation'])
 scope['disclosures']=[v for v in scope.get('disclosures',old['disclosures']) if 'existing unchanged model/native sources and device are reused' not in v]
 scope['disclosures'].append('All five frozen arms will be inferred on the accepted new GPU/driver. The original same-GPU training-through-inference criterion is not met and must remain disclosed. Historical CUDA evidence is not admission evidence for this device;no new CUDA run is claimed.')
 save('SBC_NRHBS_D_native525_scope_v3.json',scope);r=rec(HERE/'SBC_NRHBS_D_native525_scope_v3.json')
 q['bindings']['scope']=dict(r,path=q['install_root']+'/SBC_NRHBS_D_native525_scope_v3.json')
 q['disclosures']=[v for v in q['disclosures'] if 'existing unchanged model/native sources and device are reused' not in v and 'this candidate is non-executable until' not in v]
 q['disclosures'].extend(['Explicitly accepted training-to-inference GPU/driver deviation;original same-GPU condition remains unmet and is not retroactively marked PASS.',
  'All525 forwards must use the same new GPU UUID/driver across five arms. Prior CUDA evidence is historical only;no new-device CUDA preflight or prediction has run.',
  'The existing525-call budget,original N/historical and common-Q identity checks,all scientific/scoring/risk thresholds,resources and deadline remain unchanged.'])
 q['evidence']['accepted_device_protocol_amendment']=amendment;q['evidence']['current_readiness']=rec(HERE/'accepted_rebinding_current_readiness_v1.json');q['evidence']['current_assets']=rec(HERE/'assets_readonly_v1/asset_verification_receipt_v1.json')
 for k in ('counts','arms','fold','reused_assets','resources','group_budget','boundary'):assert q[k]==old[k]
 for k in ('worker','native','constructor','capture','launcher','matrix'):assert q['bindings'][k]==old['bindings'][k]
 for k in set(old['parent'])-{'identity','output','environment'}:assert q['parent'][k]==old['parent'][k]
 for k in set(old['parent']['environment'])-{'CUDA_VISIBLE_DEVICES','TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'}:assert q['parent']['environment'][k]==old['parent']['environment'][k]
 assert q['identity']==q['parent']['identity']==scope['identity_to_revalidate'] and q['identity']['gpu_uuid']==q['parent']['environment']['CUDA_VISIBLE_DEVICES']
 for k in set(scopeold)-{'status','identity_to_revalidate','planned_output','disclosures'}:assert scope[k]==scopeold[k]
 assert scope['planned_output']==q['parent']['output']==q['output'] and scope['planned_install_root']==q['install_root']
 worker=module(BASE/'sbc_native525_v1.py');frozen=Path('outputs/cranial_bcsp_scq_foldC_training_preparation_20261113_v1/candidate_payload')
 worker.validate_scope(scope,load(frozen/'fold_binding.json'),[json.loads(l) for l in (frozen/'manifest_8192.jsonl').read_text().splitlines()]);worker.validate_matrix(scope,load(BASE/'D1_four_arm_training_matrix_freeze_receipt_v1.json'))
 trial=copy.deepcopy(q);trial['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';h='a'*64;auth=dict(schema='bcsp-development-authorization-v1',request_sha256=h,explicit_user_authorization=True,user_authorization_text=h);rt=dict(schema='bcsp-development-runtime-v1',request_sha256=h,authorization_sha256='b'*64)
 worker.authorize(trial,h,auth,'b'*64,rt)
 for prior_sha in (rec(oldpath)['sha256'],'c'*64):
  bad=copy.deepcopy(auth);bad['request_sha256']=prior_sha
  try:worker.authorize(trial,h,bad,'b'*64,rt)
  except ValueError:pass
  else:raise AssertionError('foreign authorization accepted')
 budget=worker.ForwardBudget(scope['case_ids'])
 for arm in worker.ARMS:
  for cid in scope['case_ids']:budget.claim(arm,cid)
 budget.finish(525)
 assert q['counts']==worker.COUNTS and len(q['reused_assets'])==168 and len(scope['inputs'])==105
 save('CPU_metadata_rebinding_validation_v1.json',dict(status='REBINDING_METADATA_AND_EXISTING_ENTRY_CONTRACT_CPU_PASS_NO_MODEL',
  unchanged_worker=rec(BASE/'sbc_native525_v1.py'),new_scope=rec(HERE/'SBC_NRHBS_D_native525_scope_v3.json'),
  checks=dict(original_scientific_counts_and_assets_unchanged=True,all_model_native_constructor_sources_unchanged=True,same_105_cases_order_and_five_weights=True,
   exact525_forward_order=True,existing_scope_and_complete_training_matrix_validator_pass=True,new_GPU_selector_and_both_parent_identities_consistent=True,
   all_output_and_control_paths_bound=True,old_request_authorization_rejected=True,old_request_and_failure_evidence_preserved=True,
   explicit_device_deviation_bound_and_original_same_GPU_condition_not_claimed=True),
  CUDA_calls=0,model_forwards=0,checkpoint_deserializations=0,parameter_updates=0,server_writes=0))
 save('Native525_P3_rebinding_review_v2.json',dict(status='NATIVE525_REBINDING_REVIEW_PASS_WITH_ACCEPTED_CROSS_DEVICE_DEVIATION',
  original_P3=q['evidence']['original_P3_before_device_change'],metadata_CPU=rec(HERE/'CPU_metadata_rebinding_validation_v1.json'),accepted_protocol=amendment,
  current_device_snapshot=q['evidence']['current_readiness'],reused168_fresh_hash_proof=q['evidence']['current_assets'],
  worker=q['bindings']['worker'],scope=q['bindings']['scope'],matrix=q['bindings']['matrix'],
  checks=dict(unchanged_source_and_prior_six_CPU_checks_inherited=True,new_scope_metadata_regression_pass=True,explicit_cross_device_deviation_accepted=True,
   all_five_predictions_bound_to_single_new_GPU=True,all168_reused_assets_hash_match=True,all_proposed_targets_absent=True,resources_and_original_deadline_storage_gates_pass=True,
   scientific_configuration_call_budget_and_numeric_scoring_gates_unchanged=True,installation_and_execution_require_new_separate_authorization=True),
  original_training_to_inference_same_GPU_criterion_met=False,new_device_CUDA_preflight_performed=False,actual_GPU_inference_admission_claimed=False,
  disclosures=q['disclosures'],server_writes=0,model_calls=0,execution_authorized=False))
 q['evidence']['CPU_rebinding']=rec(HERE/'CPU_metadata_rebinding_validation_v1.json');q['evidence']['P3']=rec(HERE/'Native525_P3_rebinding_review_v2.json')
 q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';q['execution_authorized']=False
 name='SBC_NRHBS_D_native525_execution_request_vtsubp_v2.json';save(name,q);request=rec(HERE/name)
 sources=dict(worker=rec(BASE/'sbc_native525_v1.py'),scope=rec(HERE/'SBC_NRHBS_D_native525_scope_v3.json'),matrix=rec(BASE/'D1_four_arm_training_matrix_freeze_receipt_v1.json'))
 save('Native525_vtsubp_final_payload_sources_v2.json',dict(request=request,sources=sources,new_install_files=4,reused_files=168,transport_created=False))
 save('Native525_vtsubp_final_request_freeze_receipt_v2.json',dict(status='NATIVE525_VTSUBP_V2_PENDING_REQUEST_FROZEN_ACCEPTED_DEVICE_DEVIATION',request=request,
  original_request=rec(oldpath),accepted_protocol=amendment,identity=q['identity'],counts=q['counts'],cases_per_arm=105,arms=q['arms'],
  new_install_files_with_request=4,reused_assets=168,original_training_to_inference_same_GPU_criterion_met=False,new_device_CUDA_preflight_performed=False,
  metadata_CPU=rec(HERE/'CPU_metadata_rebinding_validation_v1.json'),P3=q['evidence']['P3'],current_readiness=q['evidence']['current_readiness'],
  old_request_not_to_be_executed=True,installation_authorized=False,prediction_authorized=False,prediction_started=False,server_writes=0,
  remaining='Freeze new four-file transport and no-overwrite mapping. Upload verification,installation,post-installation audit and unique525-call execution remain staged and separately authorized.'))
 paths=[p for p in HERE.rglob('*') if p.is_file() and p.name!='Native525_vtsubp_request_evidence_sha256_index_v2.json']
 paths += [BASE/'sbc_native525_v1.py',BASE/'D1_four_arm_training_matrix_freeze_receipt_v1.json',oldpath]
 save('Native525_vtsubp_request_evidence_sha256_index_v2.json',dict(files=[rec(p) for p in sorted(paths)],self_included=False))
 for r in load(HERE/'Native525_vtsubp_request_evidence_sha256_index_v2.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(dict(status='NATIVE525_VTSUBP_V2_PENDING_REQUEST_FROZEN',request_sha256=request['sha256'],bytes=request['bytes'],forward=525,
  accepted_device_deviation=True,original_same_GPU_criterion_met=False,model_source_unchanged=True,new_install_files=4,prediction_started=False)))
if __name__=='__main__':main()
