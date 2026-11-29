"""Freeze S_D pending request only; no authorization, installation or execution."""
from pathlib import Path
import hashlib,importlib.util,json
HERE=Path(__file__).resolve().parent;R=HERE.parent/'d1_training_preparation_v1';HROOT=HERE.parent/'d1_h_d_preparation_v1';BROOT=HERE.parent/'d1_b_d_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def module(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 q=load(HERE/'S_D_local_candidate_v1.json');cpu=load(HERE/'CPU_validation_v2/receipt_v1.json');ready=load(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json')
 assert cpu['status']=='S_ENTRY_AND_REGION_SCALE_BINDING_CPU_PASS_NOT_GPU_OR_TRAINING_PASS' and len(cpu['checks'])==7 and all(c['status']=='PASS' for c in cpu['checks'])
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 for root in (R,HROOT,BROOT):
  for r in load(root/'post_training_freeze_audit_v1/evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 assert ready['status']=='READONLY_S_D_FC780_READINESS_PASS' and ready['identity']==q['identity'] and ready['resources']==q['resources'] and ready['reused_assets_hashed']==1060
 manifest=load(HERE/'server_readonly_mt93wz_v1/verified_asset_manifest_v1.json')
 assert manifest=={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in q['reused_assets']}
 assert hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()==ready['manifest_sha256']
 targets=[q['bindings'][k]['path'] for k in ('worker','R_credential','H_credential','B_credential')]+q['control_paths'];assert ready['all_targets_absent']==targets and len(set(targets))==7
 failed=load(HERE/'CPU_validation_v1/receipt_v1.json');assert failed['status']=='CPU_FAILED_STOP_NO_AUTOMATIC_RETRY' and len(failed['checks'])==7 and all(x['status']=='PASS' for x in failed['checks'][:6]) and 'region support below 32' in failed['checks'][-1]['traceback']
 sources=load(HERE/'S_D_future_payload_sources_v1.json')['sources']
 for k,r in sources.items():assert rec(Path(r['path']))==r and {x:q['bindings'][k][x] for x in ('bytes','sha256')}=={x:r[x] for x in ('bytes','sha256')}
 entry=module('sbc_S_pending',HERE/'sbc_S_D_training_entry_v1.py');core=module('sbc_S_shared_core',R/'sbc_fc_training_core_v1.py')
 initial=load(R/'D1_shared_initial_state_v1.json');order=load(R/'D1_shared_order_v1.json');credentials={a:load(HERE/(a+'_D_pairing_freeze_credential_v1.json')) for a in ('R','H','B')}
 entry.validate(q,load(R/'D1_shared_contract_v1.json'),order,load(R/'D1_training_asset_manifest_v1.json'));entry.validate_pair(q,credentials,initial);core.validate_order(order)
 from datetime import datetime
 entry.group_feasible(q['shared_matrix']['group_budget'],ready['after']['disk_free_bytes'],datetime.fromisoformat(ready['after']['utc']).timestamp())
 assert q['common_start']['active_coefficient']==0.00398726344172444
 assert initial['starting_RNG_sha256']=='c2e1dc2df35e167329d5b213dcdc1c779cd82b92c541626dc03d9f8bfe810325'
 q['evidence']['current_readiness']=rec(HERE/'server_readonly_mt93wz_v1/readiness_receipt_v1.json')
 save('P3_S_D_preparation_review_v1.json',dict(status='S_D_MINIMAL_ENTRY_CPU_PAIRING_AND_READINESS_REVIEW_PASS',CPU=q['evidence']['CPU'],current_readiness=q['evidence']['current_readiness'],paired_R_audit=q['evidence']['paired_R_audit'],paired_H_audit=q['evidence']['paired_H_audit'],paired_B_audit=q['evidence']['paired_B_audit'],CPU_v1_failure_preserved=q['evidence']['CPU_v1_failure_preserved'],
  checks=dict(seven_CPU_checks_pass=True,actual315_training_cache_GT_EJ_labels_physical_scale_loading_verified=True,actual_batch_EJ_labels_and_physical_scale_binding_verified=True,shared_core_adapter_loss_unchanged=True,
   original_mother_not_trained_R_checkpoint=True,same_full_initial_state_and_starting_RNG=True,same_frozen780_batch_order=True,same6240_exposures60_drops=True,
   fixed_lambda_band=True,ten_monitor_autograd_calls_at_five_frozen_steps=True,only_native_FC442976_parameters_updated=True,equal_EJ_regional_band_weights=True,all_saturated_region_rows_included=True,one_to_three_mm_smoothstep_and_scale_gradient_CPU_verified=True,all1060_reused_files_freshly_hashed=True,
   same_GPU_and_new_targets_absent=True,whole_matrix_storage_and_deadline_feasible=True,no_inherited_R_training_authorization=True),
  disclosures=['CPU verification includes artificial FC/AdamW updates and real315-case GT/EJ-label/scale loading/binding; no real training or GPU call was performed.',
   'Existing admitted CUDA evidence is reused for unchanged native FC/loss/gradient paths; CPU PASS alone is not a new CUDA result or scientific effectiveness result.',
   'S restarts original donor plus fresh optimizer; R/H/B final trained weights are bound solely as pairing evidence and never used as S initial weights.',
   'Finite CUDA gradient nondeterminism remains disclosed; exact seed and starting RNG do not guarantee bitwise-identical training trajectories.',
   'CPUv1 failure is preserved: a six-point artificial fixture violated the unchanged minimum32-per-region guard. CPUv2 repeats each fixture row32times, preserving proportions and the formula, and adjusts the analytic per-row gradient accordingly; production entry/loss/guards unchanged.',
   'Readiness is a snapshot, not a GPU reservation; resources and the unchanged full-matrix deadline/storage guards must be rechecked before execution.'],
  server_writes=0,training_updates=0,GPU_calls=0,training_authorized=False))
 q['evidence']['P3']=rec(HERE/'P3_S_D_preparation_review_v1.json');q['status']='AWAITING_EXPLICIT_USER_AUTHORIZATION';q['execution_authorized']=False
 q['shared_contract_current_status']='LOCKED_AND_S_ENTRY_CPU_DEVICE_PAIRING_VERIFIED'
 name='SBC_S_D_FC780_execution_request_mt93wz_v1.json';save(name,q);r=rec(HERE/name)
 save('S_D_final_payload_sources_v1.json',dict(request=r,sources=sources,new_install_files=5,reused_files=1060,transport_created=False))
 save('S_D_final_request_freeze_receipt_v1.json',dict(status='S_D_FC780_PENDING_REQUEST_FROZEN_NO_TRAINING',request=r,arm='S',counts=q['counts'],lambda_band=q['common_start']['active_coefficient'],
  paired_R_credential=rec(HERE/'R_D_pairing_freeze_credential_v1.json'),paired_H_credential=rec(HERE/'H_D_pairing_freeze_credential_v1.json'),paired_B_credential=rec(HERE/'B_D_pairing_freeze_credential_v1.json'),shared_initial=q['bindings']['initial'],shared_order=q['bindings']['order'],shared_lambdas=q['bindings']['lambdas'],
  CPU_checks=7,P3=q['evidence']['P3'],current_readiness=q['evidence']['current_readiness'],reused_files_verified=1060,new_install_files_with_request=5,
  training_authorized=False,training_started=False,server_installations=0,GPU_preflight_repeated=False,
  remaining='Freeze minimal five-file transport and no-overwrite mapping; installation and unique S_D execution require separate authorization.'))
 paths=[HERE/n for n in (name,'S_D_final_payload_sources_v1.json','S_D_final_request_freeze_receipt_v1.json','P3_S_D_preparation_review_v1.json')]
 paths += [Path(v['path']) for v in sources.values()]+[HERE/'CPU_validation_v2/receipt_v1.json',HERE/'CPU_validation_v1/receipt_v1.json',HERE/'verify_S_D_CPU_v1.py',HERE/'verify_S_D_CPU_v2.py']+sorted((HERE/'server_readonly_mt93wz_v1').glob('*.json'))
 save('S_D_request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in paths],self_included=False))
 for v in load(HERE/'S_D_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(v['path']))==v
 print(json.dumps(dict(status='S_D_PENDING_REQUEST_FROZEN',request_sha256=r['sha256'],bytes=r['bytes'],CPU_checks=7,reused_files=1060,new_install_files=5,training_started=False)))
if __name__=='__main__':main()
