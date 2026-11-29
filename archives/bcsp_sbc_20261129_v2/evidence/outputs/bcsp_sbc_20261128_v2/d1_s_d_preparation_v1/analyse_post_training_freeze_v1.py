"""Independent offline reconstruction of S_D FC780 training audit."""
from pathlib import Path
from collections import Counter
import hashlib,json,math
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_training_freeze_audit_v1';RDIR=HERE.parent/'d1_training_preparation_v1'
H='dad6ae3344756914c4f7ceaa70b3fbec1ed4f63e3454dd75285cbe2532359aad'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 qp=HERE/'SBC_S_D_FC780_execution_request_mt93wz_v1.json';assert rec(qp)['sha256']==H;q=load(qp)
 acquisition=load(OUT/'evidence_acquisition_receipt_v1.json');assert acquisition['request_sha256']==H and acquisition['frozen_files_fresh_hashed']==1070 and acquisition['no_live_workers']
 for r in acquisition['downloaded']:assert rec(Path(r['path']))==r
 snap=load(OUT/'snapshot_before.json');assert snap==load(OUT/'snapshot_after.json');files={r['path']:r for r in snap['files']}
 assert set(files)=={'completion.json','events.jsonl','initial-FC-state.pth','ckpt-last.pth'}
 c=load(OUT/'downloaded/completion.json');events=[json.loads(s) for s in (OUT/'downloaded/events.jsonl').read_text().splitlines()]
 assert c['status']=='FC780_TRAINING_COMPLETE_AWAITING_FORMAL_FREEZE_AUDIT' and c['request_sha256']==H and c['arm']=='S' and not c['development_run']
 assert not any(r['event'] in ('failure','training_failure','failure_state','failure_state_unavailable') for r in events)
 def one(name):
  r=[r for r in events if r['event']==name];assert len(r)==1,(name,len(r));return r[0]
 order=load(RDIR/'D1_shared_order_v1.json');assets=load(RDIR/'D1_training_asset_manifest_v1.json');initial=load(RDIR/'D1_shared_initial_state_v1.json')
 ids=order['canonical_case_ids'];assert len(ids)==len(set(ids))==315 and [r['case_id'] for r in assets['cases']]==ids
 expected_batches=[]
 for epoch,perm in enumerate(order['permutations_20x315']):
  assert sorted(perm)==list(range(315))
  for b in range(39):
   ix=perm[b*8:(b+1)*8];row=dict(step=epoch*39+b+1,epoch=epoch,batch_index=b,indices=ix,case_ids=[ids[i] for i in ix]);assert order['steps'][len(expected_batches)]==row;expected_batches.append(row)
  assert order['drops'][epoch]==dict(epoch=epoch,indices=perm[312:],case_ids=[ids[i] for i in perm[312:]])
 init_event=one('initial_state');assert init_event['arm']=='S' and init_event['coefficient']==q['common_start']['active_coefficient']==0.00398726344172444 and init_event['before']==c['before']==initial['model_fingerprint_before_FC_unfreeze']
 before=c['before'];after=c['after'];fc_names=set(initial['common_FC_tensor_sha256']);assert len(fc_names)==4
 assert before['rng']==initial['starting_RNG_sha256']==after['rng'] and before['buffers']==after['buffers'] and before['modes']==after['modes']
 assert all(v is False for v in before['modes'].values()) and all(v is False for v in before['requires_grad'].values())
 for key in ('state','buffers','modes','rng'):assert init_event['after_FC_unfreeze'][key]==before[key]
 assert init_event['after_FC_unfreeze']['requires_grad']==after['requires_grad']=={n:n in fc_names for n in before['requires_grad']}
 assert init_event['optimizer_defaults']==dict(lr=3e-5,betas=[.9,.999],eps=1e-8,weight_decay=.01)
 assert all(after['state'][n]==v for n,v in before['state'].items() if n not in fc_names)
 changed={n:after['state'][n]!=before['state'][n] for n in initial['common_FC_tensor_sha256']};assert any(changed.values()) and changed==c['FC_changed']
 # Replay event state machine, including the drop update AFTER the epoch's last step.
 actual=dict(full_forward=0,FC_forward=0,loss=0,backward=0,optimizer_step=0,autograd_grad=0,exposures=0,dropped_positions=0)
 steps=[];epochs=[];call_order=[];exposure=Counter();discard=Counter();source_exposure=Counter();case_sources={r['case_id']:r['source_id'] for r in assets['cases']}
 for e in events:
  if e['event']=='call':
   assert e['kind'] in ('FC_forward','loss','backward','optimizer_step','autograd_grad');actual[e['kind']]+=1
   assert e['counts']==actual;call_order.append((e['kind'],e['phase']))
  elif e['event']=='step_complete':
   r=e['record'];target=expected_batches[len(steps)];assert e['arm']=='S'
   assert all(r[k]==target[k] for k in ('step','epoch','batch_index','case_ids'))
   actual['exposures']+=8;assert r['counts']==actual and actual['optimizer_step']==r['step']
   assert math.isfinite(r['auxiliary']) and 0<=r['auxiliary']<=1 and r['coefficient']==0.00398726344172444 and r['lr']==3e-5
   assert ('diagnostic' in r)==(r['step'] in (1,39,195,390,780))
   if 'diagnostic' in r:
    d=r['diagnostic'];assert all(math.isfinite(v) and v>0 for v in d.values())
    assert math.isclose(d['weighted_FC_ratio'],r['coefficient']*d['auxiliary_FC_norm']/d['L0_FC_norm'],rel_tol=1e-12)
   assert all(math.isfinite(r[k]) for k in ('L0','coarse_cd','dense_cd','total_loss','loss','FC_gradient_norm_before_clip','FC_gradient_norm_after_clip','seconds'))
   assert r['loss']==r['total_loss'] and math.isclose(r['loss'],r['L0']+r['coefficient']*r['auxiliary'],rel_tol=1e-6,abs_tol=1e-8) and abs(r['L0']-r['coarse_cd']-r['dense_cd'])<=1e-6
   assert r['FC_gradient_norm_before_clip']>0 and 0<r['FC_gradient_norm_after_clip']<=10.+1e-5 and r['seconds']>0
   assert r['clip_applied']==(r['FC_gradient_norm_before_clip']>10.)
   if not r['clip_applied']:assert math.isclose(r['FC_gradient_norm_before_clip'],r['FC_gradient_norm_after_clip'],rel_tol=1e-5,abs_tol=1e-6)
   exposure.update(r['case_ids']);source_exposure.update(case_sources[c] for c in r['case_ids']);steps.append(r)
  elif e['event']=='epoch_complete':
   assert e['epoch']==len(epochs) and e['arm']=='S' and e['drops']==order['drops'][len(epochs)]
   actual['dropped_positions']+=3;assert e['counts']==actual;discard.update(e['drops']['case_ids']);epochs.append(e)
 expected_calls=[(k,'step_'+str(i)) for i in range(1,781) for k in (('FC_forward','loss','autograd_grad','autograd_grad','backward','optimizer_step') if i in (1,39,195,390,780) else ('FC_forward','loss','backward','optimizer_step'))]
 assert call_order==expected_calls and len(steps)==780 and len(epochs)==20 and actual==q['counts']==c['counts']
 assert sum(exposure.values())==6240 and sum(discard.values())==60 and all(exposure[c]+discard[c]==20 for c in ids) and len(source_exposure)==63
 complete=one('training_complete');assert complete['counts']==actual and complete['after']==after and complete['FC_changed']==changed and complete['checkpoint']==c['checkpoint']
 for metadata in (c['checkpoint'],one('initial_checkpoint')['record']):
  r=files[metadata['file']];assert r['bytes']==metadata['bytes'] and r['sha256']==metadata['sha256']
 tensors=load(OUT/'CPU_checkpoint_tensors_inspection_v4.json');opt=load(OUT/'CPU_checkpoint_optimizer_inspection_v4.json');rng=load(OUT/'CPU_checkpoint_RNG_inspection_v4.json')
 assert tensors['status']=='CPU_CHECKPOINT_TENSORS_PASS' and opt['status']=='CPU_CHECKPOINT_OPTIMIZER_PASS' and rng['status']=='CPU_CHECKPOINT_INITIAL_RNG_PASS'
 for r in (tensors,opt,rng):assert not r['CUDA_initialized'] and r['model_forward']==r['parameter_updates']==0 and r['checkpoint_sha256']==files['ckpt-last.pth']['sha256'] and r['initial_sha256']==files['initial-FC-state.pth']['sha256']
 aggregate=hashlib.sha256(json.dumps(after['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 assert tensors['state_map_sha256']==aggregate and tensors['FC_changed']==changed and tensors['initial_FC_hashes']==initial['common_FC_tensor_sha256']
 assert opt['optimizer_steps']==[780.]*4 and rng['initial_rng_sha256']==initial['starting_RNG_sha256']
 group=opt['optimizer_groups'][0];assert len(opt['optimizer_groups'])==1 and group['params']==[0,1,2,3] and group['lr']==3e-5 and group['betas']==[.9,.999] and group['eps']==1e-8 and group['weight_decay']==.01
 resources=[r for r in events if r['event']=='resource'];assert len(resources)>=780
 for r in resources:
  assert r['used_MiB']<=q['resources']['device_used_MiB'] and r['rss_bytes']<=q['resources']['rss_bytes'] and r['disk_free_bytes']>=q['resources']['minimum_disk_bytes'] and r['output_bytes']<=q['resources']['output_bytes']
  if r['torch_peak_allocated_bytes'] is not None:assert 0<r['torch_peak_allocated_bytes']<=q['resources']['torch_peak_bytes']
 assert c['seconds']<=q['resources']['wall_seconds']
 auth=load(HERE/'training_execution_attempt_v1/S_D_authorization_v1.json');runtime=load(HERE/'training_execution_attempt_v1/S_D_runtime_v1.json')
 assert auth['request_sha256']==H and auth['explicit_user_authorization'] and H in auth['user_authorization_text']
 assert runtime==dict(schema='bcsp-development-runtime-v1',request_sha256=H,authorization_sha256=rec(HERE/'training_execution_attempt_v1/S_D_authorization_v1.json')['sha256'])
 assert load(HERE/'training_execution_attempt_v1/D_unique_foreground_P1_return.json')['returncode']==0
 # Independent pair checks against all three frozen predecessors; do not load trained predecessor weights as S initial.
 prior_evidence={}
 for arm,root in [('R',RDIR),('H',HERE.parent/'d1_h_d_preparation_v1'),('B',HERE.parent/'d1_b_d_preparation_v1')]:
  folder=root/'post_training_freeze_audit_v1'
  for row in load(folder/'evidence_sha256_index_v1.json')['files']:assert rec(Path(row['path']))==row
  pq=load(root/('SBC_'+arm+'_D_FC780_execution_request_mt93wz_v1.json'));pa=load(folder/'formal_post_training_freeze_receipt_v1.json');pc=load(folder/'downloaded/completion.json')
  pe=[json.loads(line) for line in (folder/'downloaded/events.jsonl').read_text().splitlines()]
  ps=[x['record'] for x in pe if x['event']=='step_complete'];pi=[x for x in pe if x['event']=='initial_state'];pd=[x for x in pe if x['event']=='epoch_complete']
  assert pa['status']=='FORMAL_READONLY_'+arm+'_D_FC780_TRAINING_FREEZE_AUDIT_PASS'
  assert q['paired_'+arm+'_request_sha256']==pa['request_sha256'] and q['paired_'+arm+'_checkpoint']==pa['measured_final_checkpoint']
  assert q['identity']==pq['identity'] and q['checkpoint']==pq['checkpoint'] and q['checkpoint']!=q['paired_'+arm+'_checkpoint']
  for k in ('initial','order','lambdas','contract','core','adapter','assets','loss','capture','constructor'):assert q['bindings'][k]==pq['bindings'][k]
  assert q['shared_matrix']==pq['shared_matrix'] and q['resources']==pq['resources']
  if arm=='B':assert q['common_start']['active_coefficient']==pq['common_start']['active_coefficient']==0.00398726344172444
  assert c['before']==pc['before']==initial['model_fingerprint_before_FC_unfreeze'] and len(pi)==1
  assert init_event['optimizer_defaults']==pi[0]['optimizer_defaults'] and init_event['after_FC_unfreeze']==pi[0]['after_FC_unfreeze']
  assert len(ps)==len(steps)==780 and len(pd)==len(epochs)==20
  for bs,old in zip(steps,ps):
   for k in ('step','epoch','batch_index','case_ids','lr'):assert bs[k]==old[k]
   for k in ('full_forward','FC_forward','loss','backward','optimizer_step','exposures','dropped_positions'):assert bs['counts'][k]==old['counts'][k]
  for be,old in zip(epochs,pd):assert be['epoch']==old['epoch'] and be['drops']==old['drops']
  assert {k:v for k,v in c['counts'].items() if k!='autograd_grad'}=={k:v for k,v in pc['counts'].items() if k!='autograd_grad'}
  assert pc['counts']['autograd_grad']==(0 if arm=='R' else 10) and c['counts']['autograd_grad']==10
  prng=load(folder/'CPU_checkpoint_RNG_inspection_v4.json');pt=load(folder/'CPU_checkpoint_tensors_inspection_v4.json')
  assert prng['initial_rng_sha256']==rng['initial_rng_sha256'] and pt['initial_FC_hashes']==tensors['initial_FC_hashes']
  prior_evidence[arm]=dict(request_sha256=pa['request_sha256'],audit=rec(folder/'formal_post_training_freeze_receipt_v1.json'),final_checkpoint=pa['measured_final_checkpoint'],exact780_batches_and20_drops=True,initial_saved_RNG_and_FC_hashes_match=True)
 pairing=dict(status='FORMAL_R_D_H_D_B_D_S_D_FC780_PAIRING_VERIFICATION_PASS',same_device=True,same_original_donor=True,same_full_initial_fingerprint=True,same_FC_initial_tensor_hashes=True,
  same_saved_starting_RNG=True,same_fresh_optimizer_defaults=True,exact780_step_by_step_batch_contents=True,exact20_epoch_drops=True,same6240_exposures60_drops=True,
  prescribed_objective_and_monitor_contracts_verified=True,no_trained_R_H_B_checkpoint_used_as_S_initial=True,
  S_request_sha256=H,prior_frozen_evidence=prior_evidence,common_starting_RNG_sha256=initial['starting_RNG_sha256'],
  S_final_checkpoint=dict(path=q['output']+'/ckpt-last.pth',bytes=files['ckpt-last.pth']['bytes'],sha256=files['ckpt-last.pth']['sha256']),
  S_lambda_band=0.00398726344172444,completion_accuracy_evaluated=False,finite_gradient_nondeterminism_remains_disclosed=True)
 save('R_D_H_D_B_D_S_D_pairing_verification_v1.json',pairing)
 save('independent_order_count_and_resource_reconstruction_v1.json',dict(status='INDEPENDENT_S_D780_RECONSTRUCTION_PASS',counts=actual,
  exact780_batches=True,exact20_epoch_drops=True,last_step_pre_drop_counter=steps[-1]['counts']['dropped_positions'],final_drop_counter=actual['dropped_positions'],
  per_case_exposures=dict(exposure),per_case_drops=dict(discard),per_source_exposures=dict(source_exposure),
  LR_values=sorted({r['lr'] for r in steps}),clip_applied_steps=sum(r['clip_applied'] for r in steps),
  max_preclip_norm=max(r['FC_gradient_norm_before_clip'] for r in steps),max_postclip_norm=max(r['FC_gradient_norm_after_clip'] for r in steps),
  resource_records=len(resources),max_torch_peak_bytes=max(r['torch_peak_allocated_bytes'] or 0 for r in resources),max_used_MiB=max(r['used_MiB'] for r in resources),
  seconds=c['seconds'],S_equal_EJ_regional_band_and_fixed_lambda_verified=True,exact10_monitor_autograd=True,monitor_steps=[1,39,195,390,780],shared_initial_and_rng_matched=True,
  actual_checkpoint_CPU_tensor_hashes_match_logged_final_state=True,actual_optimizer_four_states_step780=True,actual_initial_saved_RNG_reconstructed=True))
 save('formal_post_training_freeze_receipt_v1.json',dict(status='FORMAL_READONLY_S_D_FC780_TRAINING_FREEZE_AUDIT_PASS',request_sha256=H,arm='S',fold='D',
  measured_final_checkpoint=dict(path=q['output']+'/ckpt-last.pth',bytes=files['ckpt-last.pth']['bytes'],sha256=files['ckpt-last.pth']['sha256']),
  measured_initial_checkpoint=dict(path=q['output']+'/initial-FC-state.pth',bytes=files['initial-FC-state.pth']['bytes'],sha256=files['initial-FC-state.pth']['sha256']),
  exact_four_output_files=True,exact_output_directories=True,output_snapshots_identical=True,no_live_workers=True,
  installed_files_fresh_hash_verified=5,reused_files_fresh_hash_verified=1060,total_frozen_files_fresh_hashed=1070,
  common_initial_FC_tensor_hashes_verified_from_checkpoint=True,initial_RNG_verified_from_saved_CPU_CUDA_numpy_python_states=True,
  initial_RNG_sha256=initial['starting_RNG_sha256'],fresh_optimizer_empty_at_start=True,all_four_final_AdamW_states_step780=True,
  full_final_model_tensor_hashes_verified_on_CPU=True,only_FC_changed=True,FC_changed=changed,frozen_upstream_buffers_RNG_modes_preserved=True,
  exact780_batch_order=True,counts=actual,resource_records=len(resources),seconds=c['seconds'],
  independent_reconstruction=rec(OUT/'independent_order_count_and_resource_reconstruction_v1.json'),
  no_forward_or_update_during_audit=True,checkpoint_inspection_device='CPU only; CUDA not initialized',
  old_P1_failure_preserved=True,post_failure_lambda_amendment_disclosed=True,training_next_arm_authorized=False,pairing_verification=rec(OUT/'R_D_H_D_B_D_S_D_pairing_verification_v1.json'),
  limitations=['Audit compares actual checkpoint tensors to frozen/recorded fingerprints and independently reconstructs logged order/counters; it does not replay training or establish completion accuracy.',
   'Tail-drop count57 in the final step record precedes the final epoch event; final60 is independently reconciled, not patched.',
   'Local checkpoint-inspection rendering was compacted into three short calls before remote dispatch; experimental sources/request/thresholds remained unchanged.']))
 save('S_D_pairing_freeze_credential_v1.json',dict(status='S_D_FROZEN_CREDENTIAL_FOR_PAIRED_NATIVE_PREPARATION',request_sha256=H,
  audit=rec(OUT/'formal_post_training_freeze_receipt_v1.json'),initial=q['bindings']['initial'],order=q['bindings']['order'],lambdas=q['bindings']['lambdas'],
  shared_contract=q['bindings']['contract'],mother=q['checkpoint'],identity=q['identity'],counts=actual,
  final_checkpoint=dict(path=q['output']+'/ckpt-last.pth',bytes=files['ckpt-last.pth']['bytes'],sha256=files['ckpt-last.pth']['sha256']),
  next_training_arm=None,next_phase='N_R_H_B_S_NATIVE525_REQUEST_PREPARATION',same_initial_not_prior_trained_weights=True,same_RNG_and_order_required=True,updates=780,automatic_training=False))
 # Freeze the complete training matrix without authorizing predictions or scoring.
 matrix_arms={}
 for arm,root in [('R',RDIR),('H',HERE.parent/'d1_h_d_preparation_v1'),('B',HERE.parent/'d1_b_d_preparation_v1'),('S',HERE)]:
  folder=root/'post_training_freeze_audit_v1';audit=load(folder/'formal_post_training_freeze_receipt_v1.json')
  assert audit['status']=='FORMAL_READONLY_'+arm+'_D_FC780_TRAINING_FREEZE_AUDIT_PASS' and audit['counts']['optimizer_step']==780
  matrix_arms[arm]=dict(audit=rec(folder/'formal_post_training_freeze_receipt_v1.json'),checkpoint=audit['measured_final_checkpoint'],counts=audit['counts'],seconds=audit['seconds'])
 totals={k:sum(v['counts'][k] for v in matrix_arms.values()) for k in q['counts']}
 assert totals==dict(full_forward=0,FC_forward=3120,loss=3120,backward=3120,optimizer_step=3120,autograd_grad=30,exposures=24960,dropped_positions=240)
 save('D1_four_arm_training_matrix_freeze_receipt_v1.json',dict(status='FORMAL_R_H_B_S_FOLD_D_FC780_TRAINING_MATRIX_FREEZE_PASS',arms=matrix_arms,counts=totals,
  common_initial=q['bindings']['initial'],common_order=q['bindings']['order'],common_lambdas=q['bindings']['lambdas'],common_starting_RNG_sha256=initial['starting_RNG_sha256'],
  same_device_and_exact780_batches_verified=True,only_FC_trainable=True,identical_B_S_band_coefficient=0.00398726344172444,
  training_seconds_sum=sum(v['seconds'] for v in matrix_arms.values()),pairing_verification=rec(OUT/'R_D_H_D_B_D_S_D_pairing_verification_v1.json'),
  next_phase='Prepare separately authorized N/R/H/B/S105-case Native paired evaluation request;525 full forward calls in total.',
  prediction_authorized=False,scoring_authorized=False,accuracy_improvement_established=False,finite_gradient_nondeterminism_remains_disclosed=True))
 paths=[p for p in OUT.rglob('*') if p.is_file()]
 paths += [qp,RDIR/'D1_shared_initial_state_v1.json',RDIR/'D1_shared_order_v1.json',RDIR/'D1_shared_lambda_freeze_v1.json',Path(__file__),HERE/'verify_checkpoint_CPU_readonly_v4.py']
 save('evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(paths)],self_included=False))
 print(json.dumps(dict(status='FORMAL_S_D_FC780_TRAINING_AUDIT_PASS',checkpoint_sha256=files['ckpt-last.pth']['sha256'],counts=actual,resource_records=len(resources),next_arm_started=False)))
if __name__=='__main__':main()
