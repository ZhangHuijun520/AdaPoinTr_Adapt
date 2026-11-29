"""Freeze CPU-validated, device-bound R_D pending request; no training or installation."""
from pathlib import Path
import hashlib,importlib.util,json,sys
HERE=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 q=load(HERE/'R_D_local_candidate_v1.json');ready=load(HERE/'server_readonly_mt93wz_v2/readiness_receipt_v1.json');cpu=load(HERE/'CPU_validation_v2/receipt_v1.json')
 assert cpu['status']=='CPU_TRAINING_CONTRACT_PASS_ARTIFICIAL_ONLY_NO_REAL_TRAINING' and len(cpu['checks'])==10 and all(r['status']=='PASS' for r in cpu['checks'])
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 assert ready['status']=='READONLY_R_D_FC780_READINESS_PASS' and ready['identity']==q['identity'] and ready['resources']==q['resources'] and ready['reused_assets_hashed']==1025
 actual=[]
 for p in sorted((HERE/'server_readonly_mt93wz_v2').glob('asset_hash_batch_*.json')):actual.extend(load(p))
 assert len(actual)==len({r['path'] for r in actual})==1025
 assert [{k:r[k] for k in ('path','bytes','sha256')} for r in sorted(actual,key=lambda x:x['path'])]==q['reused_assets'] and all(r['actual_sha256']==r['sha256'] for r in actual)
 sources=load(HERE/'R_D_future_payload_sources_v1.json')['sources']
 for k,r in sources.items():
  fresh=rec(Path(r['path']))
  if fresh!=r:assert k=='worker' and fresh in cpu['sources']
  sources[k]=fresh;q['bindings'][k].update(bytes=fresh['bytes'],sha256=fresh['sha256'])
 wanted=[q['bindings'][k]['path'] for k in ('worker','core','adapter','contract','order','initial','assets','lambdas','group_budget')]+q['control_paths']
 assert ready['all_targets_absent']==wanted and len(wanted)==len(set(wanted))==12
 entry=module('sbc_pending_R_D_validator',HERE/'sbc_R_D_training_entry_v1.py');core=module('sbc_pending_training_core',HERE/'sbc_fc_training_core_v1.py')
 contract=load(HERE/'D1_shared_contract_v1.json');order=load(HERE/'D1_shared_order_v1.json');assets=load(HERE/'D1_training_asset_manifest_v1.json')
 entry.validate(q,contract,order,assets);core.validate_order(order)
 from datetime import datetime
 current=ready['after'];now=datetime.fromisoformat(current['utc']).timestamp();entry.group_feasible(q['shared_matrix']['group_budget'],current['disk_free_bytes'],now)
 assert q['common_start']['initial']['starting_RNG_sha256']=='c2e1dc2df35e167329d5b213dcdc1c779cd82b92c541626dc03d9f8bfe810325'
 q['evidence']['CPU']=rec(HERE/'CPU_validation_v2/receipt_v1.json');q['evidence']['current_readiness']=rec(HERE/'server_readonly_mt93wz_v2/readiness_receipt_v1.json')
 save('P3_R_D_preparation_review_v1.json',dict(status='R_D_TRAINING_ENTRY_CPU_AND_SHARED_CONTRACT_REVIEW_PASS',CPU=q['evidence']['CPU'],
  worker=q['bindings']['worker'],core=q['bindings']['core'],adapter=q['bindings']['adapter'],shared_contract=q['evidence']['shared_contract'],current_readiness=q['evidence']['current_readiness'],
  checks=dict(actual_FC_442976_only=True,common_donor_and_exact_starting_RNG_fingerprint_bound=True,fresh_one_group_AdamW=True,constant_lr780=True,
   fixed20x315_order_and_780_batch_contents_verified=True,exact6240_exposures60_drops=True,all315_training_cache_point_label_identities_verified=True,
   all1025_reused_files_fresh_hash_match=True,no_native_model_forward_in_training=True,R_has_no_auxiliary_or_monitor_autograd=True,
   shared_H_B_S_monitor_paths_CPU_verified=True,no_development_checkpoint_selection=True,final_step780_only=True,old_P1_authorization_not_valid_for_training=True,
   finite_grad_clip_and_no781st_update_verified=True,partial_update_failure_counts_and_state_evidence_CPU_verified=True,
   four_arm_storage_and_deadline_guard_CPU_verified=True,whole_matrix_not_pruned_by_intermediate_results=True,new_targets_absent=True),
  disclosures=['CPU tests use actual frozen FC and real AdamW on artificial tensors; no full model, real checkpoint or GPU training was run.',
   'Native constructor, FC CUDA graph, loss and gradients inherit admitted P1 sources and device; actual CUDA optimizer initialization and updates will be checked at separately authorized training startup/steps.',
   'Fixed order was generated once with CPU torch2.5.1+cu118 and is transported as frozen indices; runtime torch2.4.1 must not regenerate it.',
   'Readiness is a snapshot, not a GPU reservation. Full matrix budget/window must remain feasible before execution.',
   'Initial readiness probe stopped locally at the2048-byte command guard; v2 removed unused embedded metadata without relaxing predicates; no extra model run.',
   'The worker was then supplemented with explicit whole-matrix storage/deadline enforcement; CPUv2 binds those final worker bytes; frozen scientific settings and server asset targets unchanged.'],
  server_writes=0,real_training_updates=0,CUDA_calls=0,training_authorized=False))
 q['evidence']['P3']=rec(HERE/'P3_R_D_preparation_review_v1.json');q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';q['execution_authorized']=False
 q['shared_contract_current_status']='LOCKED_AND_ENTRY_CPU_DEVICE_VERIFIED'
 name='SBC_R_D_FC780_execution_request_mt93wz_v1.json';save(name,q);r=rec(HERE/name)
 save('R_D_final_payload_sources_v1.json',dict(request=r,sources=sources,new_install_files=10,reused_files=1025,transport_created=False))
 save('R_D_final_request_freeze_receipt_v1.json',dict(status='R_D_FC780_PENDING_REQUEST_FROZEN_NO_TRAINING',request=r,arm='R',counts=q['counts'],
  shared_initial=rec(HERE/'D1_shared_initial_state_v1.json'),shared_order=rec(HERE/'D1_shared_order_v1.json'),shared_lambdas=rec(HERE/'D1_shared_lambda_freeze_v1.json'),group_budget=rec(HERE/'D1_matrix_budget_v1.json'),
  CPU_checks=10,P3=q['evidence']['P3'],current_readiness=q['evidence']['current_readiness'],reused_files_verified=1025,
  new_install_files_with_request=10,training_authorized=False,training_started=False,server_installations=0,GPU_preflight_repeated=False,
  remaining='Prepare minimal transport; upload, install and unique R_D training execution remain separately authorized.'))
 paths=[HERE/n for n in (name,'R_D_final_payload_sources_v1.json','R_D_final_request_freeze_receipt_v1.json','P3_R_D_preparation_review_v1.json')]
 paths += [Path(r['path']) for r in sources.values()]
 paths += [HERE/'CPU_validation_v2/receipt_v1.json',HERE/'server_readonly_mt93wz_v2/readiness_receipt_v1.json']
 save('R_D_request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in paths],self_included=False))
 print(json.dumps(dict(status='R_D_FC780_PENDING_REQUEST_FROZEN',request_sha256=r['sha256'],bytes=r['bytes'],CPU_checks=10,reused_assets=1025,new_install_files=10,training_started=False)))
if __name__=='__main__':main()
