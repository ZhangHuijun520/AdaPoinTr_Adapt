"""Local candidate for read-only current readiness. No install, request execution or model import."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'p1_calibration_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def main():
 for r in load(HERE/'implementation_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 previous=OLD/'SBC_P1_calibration_execution_request_mt93wz_v1.json';assert rec(previous)['sha256']=='84a5e35eeb6a2b9f6bd747b224a5c714306650c0ee3e781ce36e7bef63d3707c'
 old=load(previous);adoption=load(HERE/'adopted_protocol_amendment_v1.json');budget=load(HERE/'P1_amendment_call_budget_v1.json')
 assert adoption['status']=='USER_ACCEPTED_ONE_TIME_POST_FAILURE_PROTOCOL_AMENDMENT_IMPLEMENTATION_ONLY'
 assert load(HERE/'P3_implementation_review_v1.json')['status']=='P3_ISOLATED_IMPLEMENTATION_AND_CPU_REVIEW_PASS_AWAITING_DEVICE_READINESS'
 ids=budget['first_batch_fixed'];cases=[copy.deepcopy(next(r for r in old['cases'] if r['case_id']==c)) for c in ids];assert len(cases)==8
 all_case_paths={r[k]['path'] for r in old['cases'] for k in ('point','labels','cache')}
 refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in old['reused_assets'] if r['path'] not in all_case_paths}
 def add(r):
  v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
 for r in cases:
  for k in ('point','labels','cache'):add(r[k])
 # Bind the failed execution's exact installed sources and ledger; do not reset its consumed counters.
 for r in old['bindings'].values():add(r)
 add(dict(rec(previous),path=old['control_paths'][0]))
 for remote in old['control_paths'][1:]:add(dict(rec(OLD/'CUDA_execution_attempt_v1'/Path(remote).name),path=remote))
 failed=OLD/'post_CUDA_failure_freeze_audit_v2'
 for n in ('events.jsonl','failure.json'):add(dict(rec(failed/'downloaded'/n),path=old['output']+'/'+n))
 install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_p1_pcap_20261128_v1')
 output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_P1_pcap_continuation_mt93wz_v1'
 sources={k:rec(HERE/n) for k,n in dict(worker='sbc_p1_continuation_entry_v1.py',core='sbc_p1_continuation_core_v1.py',
  loss='bcsp_sbc_loss_pcap_v2.py',budget='P1_amendment_call_budget_v1.json',calibration='frozen_calibration_reuse_v1.json').items()}
 bindings={k:dict(r,path=str(install/Path(r['path']).name)) for k,r in sources.items()}
 bindings.update({k:old['bindings'][k] for k in ('native','constructor','capture','launcher')})
 parent=copy.deepcopy(old['parent']);parent['environment']['CUDA_VISIBLE_DEVICES']=old['identity']['gpu_uuid']
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][k]=output+'/'+k
 q=dict(schema='bcsp-sbc-p1-pcap-continuation-v1',status='LOCAL_CANDIDATE_PENDING_CURRENT_READONLY_READINESS',execution_authorized=False,training_authorized=False,
  old_request_sha256=rec(previous)['sha256'],old_result='FAILED_STOP_NO_RETRY_NOT_ADMITTED_UNCHANGED',
  parent=parent,identity=old['identity'],resources=old['resources'],checkpoint=old['checkpoint'],chamfer=old['chamfer'],
  model_seed=old['model_seed'],head_seed=old['head_seed'],counts=budget['new_call_limits'],consumed=budget['consumed'],new_cumulative_limits=budget['new_cumulative_limits'],
  timing_batch=ids,cases=cases,bindings=bindings,reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())],
  install_root=str(install),output=output,control_paths=[str(install/n) for n in ('SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json','authorization_v1.json','runtime_v1.json')],
  adopted_amendment=adoption,lambda_candidate=load(HERE/'P1_validation_lambda_candidate_encoding_v1.json'),
  science=dict(loss='L0=CD_L1(Q,G)+CD_L1(P,G); frozen Q constant retained',lambda_H='min(.10,.20/max_vH,.25/max_gH,.50/max_pH)',
   lambda_band='min(.10,.20/max_vBS,.25/max_gBS,.50/max_pBS)',same_BS_coefficient=True,
   all_thresholds_unchanged=True,new_full_model_forward=0,new_five_batch_calibration=False,numeric_checks_share_first_R_warmup=True,
   weighted_checks_share_first_H_B_S_warmup=True,numeric_loss_abs_max=1e-6,numeric_grad_max_abs=1e-6,numeric_grad_relative_L2_max=1e-4,
   frozen_scalar_ceiling_slack=1e-12,existing_FP32_ratio_numerical_tolerance=1e-6,timing_samples_per_arm=5,warmups_per_arm=2,
   timing_batch_size=8,timing_P50_ratio_max=1.25,extra_peak_bytes_max=512*1024**2,absolute_peak_bytes_max=20*1024**3,minimum_free_bytes=1024**3),
  evidence=dict(implementation=rec(HERE/'implementation_completion_receipt_v1.json'),P3=rec(HERE/'P3_implementation_review_v1.json'),
   CPU=rec(HERE/'CPU_validation_v2/receipt_v1.json'),CPU_entry=rec(HERE/'CPU_failure_entry_v3/receipt_v1.json'),
   old_failure_audit=rec(failed/'formal_failure_freeze_receipt_v1.json'),budget=rec(HERE/'P1_amendment_call_budget_v1.json')),
  limitations=['Same historical five calibration batches, not independent replication.',
   'Original detailed native-repeat evidence and terminal fingerprint were not persisted on failure; no retroactive fabrication.',
   'New weighted graph verification is on fixed first batch; all five scalar protection/effectiveness checks use frozen old measurements.',
   'No model quality or training admission inferred from CPU results or scalar feasibility.'],
  execution_policy=dict(separate_install_authorization=True,separate_exact_request_execution_authorization=True,maximum_attempts=1,
   foreground_worker=True,automatic_retry=False,resume=False,controls_must_be_new=True,output_must_be_absent=True,training=False,development=False,BNCal=False))
 assert set(r['path'] for r in q['reused_assets']).isdisjoint({r['path'] for k,r in bindings.items() if k in sources})
 save('continuation_local_candidate_v1.json',q);save('continuation_future_payload_sources_v1.json',dict(sources=sources,files_without_request=5))
 print(json.dumps(dict(status=q['status'],cases=len(cases),reused_files=len(refs),new_payload_without_request=5)))
if __name__=='__main__':main()
