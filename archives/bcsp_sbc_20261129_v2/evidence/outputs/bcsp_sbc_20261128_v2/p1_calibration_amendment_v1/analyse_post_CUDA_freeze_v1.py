"""Independent stdlib-only reconstruction of amended P1 admission from frozen evidence."""
from pathlib import Path
import hashlib,json,math,statistics,struct
HERE=Path(__file__).resolve().parent;OUT=HERE/'post_CUDA_freeze_audit_v1'
H='3e875892714b6fef8beb15e7f153c48c69251da56d53a4c3fe63a5a8191186eb'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (OUT/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def close(a,b,rel=1e-12,abs_tol=1e-12):assert math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,rel_tol=rel,abs_tol=abs_tol),(a,b)
def fp32(v):return struct.unpack('>f',struct.pack('>f',v))[0]
def main():
 qpath=HERE/'SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json';assert rec(qpath)['sha256']==H;q=load(qpath)
 acquisition=load(OUT/'evidence_acquisition_receipt_v1.json');assert acquisition['status']=='READONLY_POST_CUDA_EVIDENCE_ACQUISITION_COMPLETE_PENDING_RECALCULATION' and acquisition['request_sha256']==H
 for r in acquisition['downloaded']:assert rec(Path(r['path']))==r
 assert load(OUT/'snapshot_before.json')==load(OUT/'snapshot_after.json')
 assert acquisition['frozen_files_fresh_hashed']==105 and acquisition['no_live_workers']
 c=load(OUT/'downloaded/completion.json');events=[json.loads(s) for s in (OUT/'downloaded/events.jsonl').read_text().splitlines()]
 assert c['status']=='AMENDED_P1_CACHE_NUMERIC_GRADIENT_RESOURCE_PASS' and c['request_sha256']==H
 assert not any(r['event'] in ('failure','core_failure','resource_failure','terminal_state_capture_failed') for r in events)
 def selected(name):return [r for r in events if r['event']==name]
 def one(name):
  rows=selected(name);assert len(rows)==1,(name,len(rows));return rows[0]
 # Reconstruct every counted operation from event sequence; ignore the reported final counters until comparison.
 budget=load(HERE/'P1_amendment_call_budget_v1.json');actual={k:0 for k in q['counts']};expected=[]
 for row in budget['schedule']:
  phase=row['arm']+('_warmup_' if row['repeat']<2 else '_measure_')+str(row['repeat'])
  expected += [(kind,phase) for kind in ['extra_FC_forward']+['autograd_grad']*row['autograd_grad']+['backward']]
 calls=selected('call');assert [(r['kind'],r['phase']) for r in calls]==expected and len(calls)==69
 for r in calls:
  actual[r['kind']]+=1;assert r['counts']==actual and all(v<=q['counts'][k] for k,v in actual.items())
 assert actual==q['counts']==c['counts']==dict(full_forward=0,native_FC_calls=0,extra_FC_forward=28,autograd_grad=13,backward=28,optimizer_step=0)
 cumulative={k:actual[k]+budget['consumed'][k] for k in actual};assert cumulative==budget['new_cumulative_limits']==q['new_cumulative_limits']
 assert cumulative==dict(full_forward=335,native_FC_calls=335,extra_FC_forward=50,autograd_grad=36,backward=28,optimizer_step=0)
 # Coefficients reconstructed without importing the production loss or trusting stored gate flags.
 cal=load(HERE/'frozen_calibration_reuse_v1.json')['records'];ratios={a:[] for a in ('H','B','S')}
 for r in cal:
  assert all(math.isfinite(r[k]) and r[k]>1e-12 for k in ('L0','grad_L0_FC','grad_L0_P'))
  for a in ratios:
   vals=[r[a][k] for k in ('value','grad_FC','grad_P')];assert all(math.isfinite(v) and v>=0 for v in vals)
   ratios[a].append([vals[0]/r['L0'],vals[1]/r['grad_L0_FC'],vals[2]/r['grad_L0_P']])
 def choose(arms):
  maxima=[max(r[j] for a in arms for r in ratios[a]) for j in range(3)]
  return min(.1,*[limit/v if v>0 else math.inf for limit,v in zip((.2,.25,.5),maxima)])
 lambdas=dict(lambda_H=choose(('H',)),lambda_band=choose(('B','S')))
 enc={k:dict(value=v,binary64_hex=struct.pack('>d',v).hex(),float_hex=v.hex(),effective_FP32=fp32(v),effective_FP32_hex=struct.pack('>f',v).hex()) for k,v in lambdas.items()}
 candidate=one('calibration_candidate');frozen=one('lambda_frozen_for_admission')
 assert candidate['encoding']==frozen['encoding']==c['lambda_freeze']==enc and candidate['ratios']==ratios
 planned=q['lambda_candidate']['coefficients']
 for k,v in enc.items():
  assert planned[k]['decimal']==v['value'] and planned[k]['binary64_hex']==v['binary64_hex'] and planned[k]['effective_FP32']==v['effective_FP32'] and planned[k]['effective_FP32_big_endian_hex']==v['effective_FP32_hex']
 scalar_gates={}
 for a,rows in ratios.items():
  lam=lambdas['lambda_H' if a=='H' else 'lambda_band'];effective=fp32(lam)
  weighted=[dict(loss=lam*r[0],FC=lam*r[1],P=lam*r[2]) for r in rows]
  effective_weighted=[dict(loss=effective*r[0],FC=effective*r[1],P=effective*r[2]) for r in rows]
  assert candidate['gates'][a]['weighted']==weighted and candidate['gates'][a]['FP32_coefficient_weighted']==effective_weighted
  count=sum(v['FC']>=.02 for v in weighted);assert count>=4 and count==candidate['gates'][a]['effective_batches']
  assert all(v['loss']<=.2+1e-12 and v['FC']<=.25+1e-12 and v['P']<=.5+1e-12 for v in weighted)
  assert all(v['loss']<=.2+1e-6 and v['FC']<=.25+1e-6 and v['P']<=.5+1e-6 for v in effective_weighted) and sum(v['FC']>=.02-1e-6 for v in effective_weighted)>=4
  scalar_gates[a]=dict(maximum={k:max(v[k] for v in weighted) for k in ('loss','FC','P')},effective_FC_batches=count)
 # Original and bridged numeric checks: compare measured errors with original limits, not PASS flags.
 numeric=[r['record'] for r in selected('numeric_check')];assert numeric==c['numeric'] and {r['check'] for r in numeric}=={'original_repeat','bridge_repeat','bridge_vs_original'}
 for r in numeric:
  assert math.isfinite(r['loss_abs']) and 0<=r['loss_abs']<=1e-6
  for k in ('FC','P'):assert 0<=r[k]['max_abs']<=1e-6 and 0<=r[k]['relative_L2']<=1e-4
 # Actual weighted first-batch gradients and independent norm/ratio recalculation.
 weighted_records=[r['record'] for r in selected('actual_weighted_gradient')];assert weighted_records==c['weighted'] and [r['arm'] for r in weighted_records]==['H','B','S']
 shapes={'decode_head.layer.fc1.weight':393216,'decode_head.layer.fc1.bias':512,'decode_head.layer.fc2.weight':49152,'decode_head.layer.fc2.bias':96}
 weighted_summary=[]
 for r in weighted_records:
  a=r['arm'];lam=lambdas['lambda_H' if a=='H' else 'lambda_band'];effective=fp32(lam)
  assert r['coefficient']==lam and r['effective_FP32']==effective
  for key in ('actual_weighted_gradient','baseline_gradient'):
   info=r[key];assert set(info['parameters'])==set(shapes)
   for k,v in info['parameters'].items():assert v['numel']==shapes[k] and 0<v['nonzero']<=v['numel'] and math.isfinite(v['norm'])
   close(info['FC'],math.sqrt(sum(v['norm']**2 for v in info['parameters'].values())))
   assert info['FC']>1e-12 and info['P']>1e-12
  for k in ('FC','P'):
   close(r['ratios'][k],r['actual_weighted_gradient'][k]/r['baseline_gradient'][k])
   n=r['frozen_'+k+'_norm'];target=effective*cal[0][a]['grad_'+k]
   close(n['actual'],r['actual_weighted_gradient'][k]);close(n['expected'],target)
   err=abs(n['actual']-target);close(n['abs_error'],err);close(n['relative_error'],err/target)
   assert err<=1e-6 or err/target<=1e-4
   assert 0<=r[k+'_sum']['max_abs']<=1e-6 and 0<=r[k+'_sum']['relative_L2']<=1e-4
  assert 0<=r['ratios']['loss']<=.2+1e-6 and .02-1e-6<=r['ratios']['FC']<=.25+1e-6 and 0<=r['ratios']['P']<=.5+1e-6
  close(r['ratios']['loss'],effective*cal[0][a]['value']/cal[0]['L0'],rel=1e-4,abs_tol=1e-6)
  weighted_summary.append(dict(arm=a,ratios=r['ratios'],FC_sum_error=r['FC_sum'],P_sum_error=r['P_sum']))
 cache=selected('cache_FC_identity');assert [r['arm'] for r in cache]==['R','H','B','S']
 assert all(0<=r['max_abs']<=1e-5 and r['hard_cap']==1e-5 for r in cache)
 # Independently rebuild P50 and relative resource tests from per-iteration measurements.
 iterations=selected('FC_iteration');assert len(iterations)==28 and [(r['arm'],r['repeat']) for r in iterations]==[(r['arm'],r['repeat']) for r in budget['schedule']]
 timing_events=selected('timing_arm');assert [r['arm'] for r in timing_events]==['R','H','B','S'];timing={}
 for arm in ('R','H','B','S'):
  records=[r for r in iterations if r['arm']==arm];assert all(r['measured']==(r['repeat']>=2) and math.isfinite(r['seconds']) and r['seconds']>0 for r in records)
  measured=[r['seconds'] for r in records if r['measured']];assert len(measured)==5
  stored=next(r['record'] for r in timing_events if r['arm']==arm);assert stored==c['timing'][arm] and stored['samples']==measured
  close(stored['P50'],statistics.median(measured));assert stored['peak_allocated_bytes']<=20*1024**3 and stored['free_bytes']>=1024**3
  timing[arm]=stored
 relative=[]
 for arm in ('H','B','S'):
  relative.append(dict(arm=arm,P50_ratio=timing[arm]['P50']/timing['R']['P50'],extra_peak_bytes=timing[arm]['peak_allocated_bytes']-timing['R']['peak_allocated_bytes']))
 assert [r['record'] for r in selected('relative_resource_gate')]==relative
 assert all(r['P50_ratio']<=1.25 and r['extra_peak_bytes']<=512*1024**2 for r in relative)
 resources=selected('resource');assert len(resources)>=28
 for r in resources:
  assert r['used_MiB']<=q['resources']['device_used_MiB'] and r['rss_bytes']<=q['resources']['rss_bytes'] and r['disk_free_bytes']>=q['resources']['minimum_disk_bytes'] and r['output_bytes']<=q['resources']['output_bytes']
  if r['torch_peak_allocated_bytes'] is not None:assert 0<r['torch_peak_allocated_bytes']<=q['resources']['torch_peak_bytes']
 assert c['seconds']<=q['resources']['wall_seconds']
 recorded_peak=max(r['torch_peak_allocated_bytes'] or 0 for r in resources);assert recorded_peak==c['torch_peak_allocated_bytes_all_phases'] and recorded_peak>=max(r['peak_allocated_bytes'] for r in timing.values())
 # Match event and completion fingerprints, and link full tensor hashes to previously audited donor.
 before=one('state_before');terminal=one('terminal_state');assert before['fingerprint']==c['before']==c['after']==terminal['fingerprint']
 assert terminal['before_available'] and terminal['exact_match'] and terminal['all_grad_none'] and not terminal['primary_failure'] and terminal['counts']==actual
 assert all(v is False for v in c['before']['modes'].values()) and all(v is False for v in c['before']['requires_grad'].values())
 priorpath=HERE.parent/'p0c_remaining300_preparation_v1/post_collection_freeze_audit_v1/downloaded/completion.json';prior=load(priorpath)
 assert c['before']==prior['state_before']==prior['state_after']
 auth=load(HERE/'CUDA_execution_attempt_v1/authorization_v1.json');rt=load(HERE/'CUDA_execution_attempt_v1/runtime_v1.json')
 assert auth['schema']=='bcsp-development-authorization-v1' and auth['request_sha256']==H and auth['explicit_user_authorization'] and H in auth['user_authorization_text']
 assert rt==dict(schema='bcsp-development-runtime-v1',request_sha256=H,authorization_sha256=rec(HERE/'CUDA_execution_attempt_v1/authorization_v1.json')['sha256'])
 oldaudit=q['evidence']['old_failure_audit'];assert rec(Path(oldaudit['path']))==oldaudit and load(Path(oldaudit['path']))['admitted'] is False
 assert c['old_P1_result']=='FAILED_NOT_ADMITTED_UNCHANGED' and c['native_identity_detail_not_recreated'] and not c['training_authorized']
 save('independent_gate_reconstruction_v1.json',dict(status='ALL_AMENDED_P1_RECORDED_GATES_RECONSTRUCTED_PASS',request_sha256=H,
  actual_counts=actual,cumulative_counts=cumulative,lambda_values=lambdas,scalar_five_batch_gates=scalar_gates,
  numeric_checks=numeric,actual_first_batch_weighted_gradients=weighted_summary,relative_resource_gates=relative,
  resource_records=len(resources),max_torch_peak_bytes=recorded_peak,cache_FC_identity_max_abs=max(r['max_abs'] for r in cache),
  state_RNG_fingerprint_event_completion_agreement=True,full_state_matches_previously_audited_donor=True,
  raw_gradient_vector_replay=False,limitations=['Numeric/vector error norms and model fingerprints are frozen observer measurements; raw gradient vectors and post-run live tensors are not available for a new independent vector replay.',
   'All five scalar batch gates reuse frozen prior measurements; fresh weighted graph verification covers the fixed first batch.',
   'Original detailed native-repeat record was not persisted; this audit does not recreate it or erase the old P1 failure.']))
 save('P1_admitted_lambda_freeze_v1.json',dict(status='AMENDED_P1_AUDITED_COEFFICIENT_FREEZE_FOR_TRAINING_PREPARATION',request_sha256=H,
  coefficients=enc,same_BS_coefficient=True,original_P1_failed=True,post_failure_amendment_disclosed=True,
  frozen_five_batches=q['bindings']['calibration'],source_loss=q['bindings']['loss'],mother_checkpoint=q['checkpoint'],
  training_execution_authorized=False,training_effectiveness_established=False))
 save('formal_post_CUDA_freeze_receipt_v1.json',dict(status='FORMAL_READONLY_AMENDED_P1_POST_CUDA_FREEZE_AUDIT_PASS',request_sha256=H,
  admitted_under_user_accepted_amendment=True,original_P1_failure_unchanged=True,
  installed_files_fresh_hash_verified=6,reused_assets_fresh_hash_verified=94,total_frozen_files_fresh_hashed=105,
  output_files=['completion.json','events.jsonl'],exact_output_directory_set=True,output_snapshots_identical=True,live_workers=0,one_way_control_chain_verified=True,
  counts=actual,cumulative_counts=cumulative,scalar_calibration_batches_reused=5,numeric_checks=3,actual_weighted_first_batch_checks=3,
  complete_timing_arms=['R','H','B','S'],measured_samples_per_arm=5,resource_records=len(resources),max_torch_peak_bytes=recorded_peak,
  full_model_state_buffers_modes_RNG_flags_fingerprints_equal=True,terminal_all_grads_none=True,state_matches_audited_mother=True,
  independent_gate_reconstruction=rec(OUT/'independent_gate_reconstruction_v1.json'),lambda_freeze=rec(OUT/'P1_admitted_lambda_freeze_v1.json'),
  remote_writes=0,new_model_calls=0,new_parameter_updates=0,training_authorized=False,
  conclusion='Amended cache-only numerical/gradient/resource admission passed and evidence frozen. Eligible to prepare, not execute, the original FoldD R/H/B/S FC780-step paired training contract.',
  limitation='No completion quality claim. Old failed request remains failed; missing old native details are disclosed, not retroactively repaired.'))
 paths=[p for p in OUT.rglob('*') if p.is_file()]
 paths += [HERE/'SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json',HERE/'adopted_protocol_amendment_v1.json',HERE/'P1_amendment_call_budget_v1.json',priorpath,Path(__file__)]
 save('evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(paths)],self_included=False))
 print(json.dumps(dict(status='FORMAL_AMENDED_P1_AUDIT_AND_ADMISSION_PASS',counts=actual,resource_records=len(resources),max_torch_peak_bytes=recorded_peak,relative_resources=relative,training_authorized=False)))
if __name__=='__main__':main()
