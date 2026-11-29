"""Freeze final separately authorizable cache-only P1 continuation. No remote action."""
from pathlib import Path
import hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 for r in load(HERE/'implementation_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 q=load(HERE/'continuation_local_candidate_v1.json');ready=load(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json')
 assert ready['status']=='READONLY_P1_PCAP_CONTINUATION_READINESS_PASS' and ready['identity']==q['identity'] and ready['resources']==q['resources']
 observed=[]
 for p in sorted((HERE/'server_readonly_mt93wz_v1').glob('asset_hash_batch_*.json')):observed.extend(load(p))
 assert len(observed)==ready['reused_assets_hashed']==len(q['reused_assets'])==94
 assert [{k:r[k] for k in ('path','bytes','sha256')} for r in observed]==q['reused_assets']
 assert all(r['actual_sha256']==r['sha256'] for r in observed)
 sources=load(HERE/'continuation_future_payload_sources_v1.json')['sources']
 for k,r in sources.items():
  assert rec(Path(r['path']))==r and q['bindings'][k]['bytes']==r['bytes'] and q['bindings'][k]['sha256']==r['sha256']
 wanted=[q['bindings'][k]['path'] for k in ('worker','core','loss','budget','calibration')]+q['control_paths']
 assert len(wanted)==len(set(wanted))==8 and ready['all_targets_absent']==wanted
 assert set(q['timing_batch'])=={r['case_id'] for r in q['cases']} and len(q['cases'])==8
 # Exercise the actual frozen entry validator on this concrete request; no torch import or execution.
 p=HERE/'sbc_p1_continuation_entry_v1.py';s=importlib.util.spec_from_file_location('sbc_final_pending_request_validator',p);entry=importlib.util.module_from_spec(s);s.loader.exec_module(entry)
 entry.validate(q,load(HERE/'P1_amendment_call_budget_v1.json'),load(HERE/'frozen_calibration_reuse_v1.json'))
 q.update(status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,training_authorized=False)
 q['evidence']['current_readiness']=rec(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json')
 q['evidence']['implementation_index']=rec(HERE/'implementation_evidence_sha256_index_v1.json')
 save('final_request_compatibility_review_v1.json',dict(status='FROZEN_ENTRY_VALIDATOR_AND_CURRENT_BINDING_PASS_NO_GPU',
  implementation_P3=q['evidence']['P3'],current_readiness=q['evidence']['current_readiness'],source=rec(p),
  checks=dict(actual_frozen_entry_validate_passed=True,budget_and_consumed_counts_exact=True,cached_input_cases_exact8=True,
   calibration_records_reused5=True,all94_reused_files_fresh_hashed=True,new_target_set_exact=True,new_roots_absent=True,
   current_GPU_environment_bound=True,old_worker_sources_and_failure_controls_preserved=True,
   original_launcher_reused_by_exact_hash=True,implementation_source_bytes_unchanged=True,
   no_new_full_forward=True,no_optimizer_steps=True,separate_authorization_required=True),
  limitation='Current readiness snapshot is not installation or CUDA admission; all startup conditions need revalidation at each authorized mutation/execution.',
  server_writes=0,model_imports=0,CUDA_calls=0))
 q['evidence']['final_compatibility_review']=rec(HERE/'final_request_compatibility_review_v1.json')
 name='SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json';save(name,q);request=rec(HERE/name)
 save('final_continuation_payload_sources_v1.json',dict(request=request,sources=sources,new_install_file_count=6,
  reused_launcher=q['bindings']['launcher'],minimum_transport_not_created=True))
 save('final_continuation_request_freeze_receipt_v1.json',dict(status='FINAL_NEW_REQUEST_FROZEN_AWAITING_SEPARATE_AUTHORIZATION',
  request=request,new_counts=q['counts'],already_consumed=q['consumed'],new_cumulative_limits=q['new_cumulative_limits'],
  data_cases=8,reused_scalar_calibration_batches=5,reused_asset_files_verified=94,current_readiness=q['evidence']['current_readiness'],
  CPU_core_checks=9,CPU_entry_checks=5,implementation_P3=q['evidence']['P3'],compatibility_review=q['evidence']['final_compatibility_review'],
  old_failed_request_reused_for_execution=False,old_failure_result_unchanged=True,new_execution_request_authorized=False,
  installation_performed=False,CUDA_executed=False,training_authorized=False,transport_created=False,
  startup_revalidation_required=True,remaining_action='Freeze minimal six-file transport and no-overwrite mapping; upload/install/execution each within separately authorized scope.'))
 paths=[HERE/n for n in (name,'final_request_compatibility_review_v1.json','final_continuation_payload_sources_v1.json','final_continuation_request_freeze_receipt_v1.json')]
 paths += [Path(r['path']) for r in sources.values()]
 paths += [HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json',HERE/'P3_implementation_review_v1.json',HERE/'implementation_evidence_sha256_index_v1.json']
 save('final_request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in paths],self_included=False))
 print(json.dumps(dict(status='FINAL_PENDING_REQUEST_FROZEN',request_sha256=request['sha256'],bytes=request['bytes'],new_install_files=6,reused_assets=94,model_calls=0)))
if __name__=='__main__':main()
