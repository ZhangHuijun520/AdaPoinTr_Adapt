"""CPU-only shared D1 warm-start/order/asset lock. No real model construction."""
from pathlib import Path
import hashlib,json,os
import numpy as np
import torch
BASE=Path(__file__).resolve().parent;P1=BASE/'p1_calibration_amendment_v1';OUT=BASE/'d1_training_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 assert os.environ['CUDA_VISIBLE_DEVICES']=='-1' and not torch.cuda.is_initialized();OUT.mkdir()
 audit=P1/'post_CUDA_freeze_audit_v1';receipt=load(audit/'formal_post_CUDA_freeze_receipt_v1.json')
 assert receipt['status']=='FORMAL_READONLY_AMENDED_P1_POST_CUDA_FREEZE_AUDIT_PASS' and receipt['admitted_under_user_accepted_amendment']
 for r in load(audit/'evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 donor=load(audit/'downloaded/completion.json')['before'];q=load(BASE/'p0c_remaining300_preparation_v1/SBC_P0c_remaining300_execution_request_mt93wz_v1.json')
 ids=q['canonical_case_ids_315'];assert len(ids)==len(set(ids))==315
 pilotroot=BASE/'p0b_pilot15_preparation_v1/constructor_request_v2';pilot=load(pilotroot/'SBC_P0b_pilot15_execution_request_mt93wz_v2.json')
 pilotlocal=pilotroot/'post_collection_freeze_audit_v2/downloaded';newlocal=BASE/'p0c_remaining300_preparation_v1/post_collection_freeze_audit_v1/downloaded'
 originals={r['case_id']:r for r in load(BASE/'p0a_readonly_v1/D315_label_point_identity_readonly_v1.json')['files']}
 rows={r['case_id']:r for r in q['cases']+pilot['cases']};assert set(rows)==set(ids)
 snap={r['relative_path']:r for r in load(BASE/'p0c_remaining300_preparation_v1/post_collection_freeze_audit_v1/artifact_snapshot_after.json')['files']}
 pilotcaches={r['case_id']:r for r in q['pilot']['caches']};local=[];cases=[]
 for cid in ids:
  r=dict(rows[cid]);origin=originals[cid];cache_name=cid+'.npz'
  if cid in pilotcaches:remote=pilotcaches[cid];cache=pilotlocal/cache_name
  else:
   entry=snap[cache_name];remote=dict(path=q['output']+'/'+cache_name,bytes=entry['bytes'],sha256=entry['sha256']);cache=newlocal/cache_name
  assert {k:rec(cache)[k] for k in ('bytes','sha256')}=={k:remote[k] for k in ('bytes','sha256')}
  for key in ('point','labels'):assert rec(Path(origin[key]['path']))==origin[key] and {k:origin[key][k] for k in ('bytes','sha256')}=={k:r[key][k] for k in ('bytes','sha256')}
  with np.load(cache,allow_pickle=False) as z:arr={k:z[k] for k in ('H','Q','P0')}
  with np.load(origin['point']['path'],allow_pickle=False) as z:g=z['implant']
  with np.load(origin['labels']['path'],allow_pickle=False) as z:labels=z['labels_G']
  assert arr['H'].shape==(256,384) and arr['Q'].shape==(256,3) and arr['P0'].shape==g.shape==(8192,3)
  assert all(a.dtype==np.float32 and np.isfinite(a).all() for a in [*arr.values(),g])
  assert labels.dtype==np.uint8 and labels.shape==(8192,) and set(np.unique(labels))=={0,1}
  assert hashlib.sha256(g.tobytes()).hexdigest()==r['target_sha256'] and hashlib.sha256(labels.tobytes()).hexdigest()==r['labels_array_sha256']
  r['cache']=remote;r['array_hashes']={k:hashlib.sha256(a.tobytes()).hexdigest() for k,a in arr.items()}
  cases.append(r);local.append(dict(case_id=cid,cache=rec(cache),point=origin['point'],labels=origin['labels']))
 generator=torch.Generator(device='cpu').manual_seed(2026112807)
 matrix=torch.stack([torch.randperm(315,generator=generator) for _ in range(20)]).tolist()
 steps=[];drops=[]
 for epoch,order in enumerate(matrix):
  assert sorted(order)==list(range(315));drops.append(dict(epoch=epoch,indices=order[312:],case_ids=[ids[i] for i in order[312:]]))
  for b in range(39):
   ix=order[b*8:(b+1)*8];steps.append(dict(step=len(steps)+1,epoch=epoch,batch_index=b,indices=ix,case_ids=[ids[i] for i in ix]))
 assert len(steps)==780 and sum(len(r['case_ids']) for r in steps)==6240 and sum(len(r['indices']) for r in drops)==60
 save('D1_training_asset_manifest_v1.json',dict(status='ALL315_LOCAL_FROZEN_TRAINING_ASSETS_VERIFIED',cases=cases,canonical_case_ids=ids,development_cases_included=False))
 save('D1_local_asset_sources_v1.json',dict(cases=local))
 save('D1_shared_order_v1.json',dict(status='FROZEN_COMMON_ORDER_FOR_R_H_B_S',seed=2026112807,algorithm='torch.randperm315 with independent CPU Generator;20 consecutive permutations',
  generator_torch_version=torch.__version__,generator_device='cpu',runtime_must_not_regenerate=True,
  canonical_case_ids=ids,permutations_20x315=matrix,steps=steps,drops=drops,batch_size=8,epochs=20,updates=780,exposures=6240,drops_count=60))
 save('D1_shared_initial_state_v1.json',dict(status='FROZEN_INHERITED_MOTHER_AND_ACTUAL_P1_START_FINGERPRINT',mother=q['checkpoint'],construction_seed=2026112807,
  model_seed=2026112102,head_seed=2026112402,model_fingerprint_before_FC_unfreeze=donor,
  common_FC_tensor_sha256={k:v for k,v in donor['state'].items() if k.startswith('decode_head.')},
  starting_RNG_sha256=donor['rng'],first_arm_must_match_before_step=True,
  rule='Reproduce admitted seeded constructor and strict donor load; do not reinitialize FC or reseed after construction. Order is precomputed and never consumes global RNG.',
  optimizer_initial_state='fresh empty AdamW state, one group containing exactly4 FC parameters; constructor must preserve frozen RNG fingerprint',
  provenance=rec(audit/'downloaded/completion.json'),independent_initial_model_forward_required=False))
 save('D1_shared_lambda_freeze_v1.json',load(audit/'P1_admitted_lambda_freeze_v1.json'))
 save('D1_matrix_budget_v1.json',dict(status='FOUR_ARM_FULL_MATRIX_BUDGET_LOCK_NOT_EXECUTION_AUTHORIZATION',arm_order=['R','H','B','S'],N_updates=0,
  per_arm=dict(optimizer_steps=780,FC_forward=780,backward=780,exposures=6240,dropped_positions=60,full_model_forward=0),
  total_training=dict(optimizer_steps=3120,FC_forward=3120,backward=3120,exposures=24960,dropped_positions=240,full_model_forward=0,autograd_grad=30),
  gradient_monitor_steps=[1,39,195,390,780],gradient_monitor=dict(R=0,H=10,B=10,S=10),
  prediction_not_authorized=dict(N_R_H_B_S_native_forward=525,per_arm_cases=105),
  time_budget=dict(training_per_arm_wall_seconds=1800,total_training_wall_seconds=7200,native_prediction_seconds=3600,CPU_scoring_seconds=7200,
   archive_transfer_seconds=3600,freeze_audit_reserve_seconds=14400,total_remaining_phase_seconds=36000,
   hard_deadline_Asia_Shanghai='2026-11-30T23:59:00+08:00',hard_deadline_UTC='2026-11-30T15:59:00+00:00'),
  resource_budget=dict(training_output_cap_each_bytes=2*1024**3,prediction_output_reserve_bytes=2*1024**3,minimum_disk_reserve_bytes=4*1024**3,conservative_total_remaining_storage_bytes=14*1024**3),
  timing_basis='Admitted measured FC+loss+backward P50 only; 30-minute per-arm ceilings are conservative budgets including optimizer, fingerprints and I/O, not measured duration predictions.',
  GPU_reservation_guaranteed=False,same_GPU_group_window_confirmation_required_before_first_training_execution=True,
  no_partial_matrix_for_candidate_selection=True,deadline_or_resource_insufficiency='TIME_BUDGET_STOP; do not drop controls or extend training',
  training_authorized=False))
 save('D1_shared_contract_v1.json',dict(status='SHARED_FOUR_ARM_CONTRACT_FROZEN_PENDING_VALIDATED_R_ENTRY_AND_CURRENT_READINESS',
  fold='D',mother_seed=2026112102,refinement_seed=2026112807,arms=['R','H','B','S'],trainable='native decode_head only',trainable_parameters=442976,
  whole_eval=True,FP32=True,AMP=False,TF32=False,augmentation=False,
  optimizer=dict(name='AdamW',lr=3e-5,betas=[.9,.999],eps=1e-8,weight_decay=.01,clip_max_norm=10.,groups=1,parameter_tensors=4,lr_schedule='constant'),
  updates_each=780,epochs=20,batch=8,drop_last=True,final_checkpoint_step=780,development_checkpoint_selection=False,
  order=rec(OUT/'D1_shared_order_v1.json'),initial=rec(OUT/'D1_shared_initial_state_v1.json'),lambdas=rec(OUT/'D1_shared_lambda_freeze_v1.json'),
  assets=rec(OUT/'D1_training_asset_manifest_v1.json'),matrix_budget=rec(OUT/'D1_matrix_budget_v1.json'),P1_audit=rec(audit/'formal_post_CUDA_freeze_receipt_v1.json'),
  original_P1_failure_retained=True,one_time_amendment=rec(P1/'adopted_protocol_amendment_v1.json'),
  steps_must_follow_exact_order=True,training_monitor_gates='nonfinite/identity stops; no new efficacy thresholds from training dynamics',execution_authorized=False))
 assert not torch.cuda.is_initialized()
 print(json.dumps(dict(status='D1_SHARED_LOCK_CREATED',cases=315,steps=780,exposures=6240,arms=4,RNG_sha256=donor['rng'],CUDA_calls=0)))
if __name__=='__main__':main()
