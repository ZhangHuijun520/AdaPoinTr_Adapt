"""Local R_D candidate and exact future payload; no install or training."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;P1=BASE/'p1_calibration_amendment_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 cpu=load(HERE/'CPU_validation_v1/receipt_v1.json');assert cpu['status']=='CPU_TRAINING_CONTRACT_PASS_ARTIFICIAL_ONLY_NO_REAL_TRAINING' and len(cpu['checks'])==9
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 previous=load(P1/'SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json');manifest=load(HERE/'D1_training_asset_manifest_v1.json')
 olddata={r[k]['path'] for r in previous['cases'] for k in ('point','labels','cache')}
 refs={r['path']:{k:r[k] for k in ('bytes','sha256')} for r in previous['reused_assets'] if r['path'] not in olddata}
 def add(r):
  v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
 for row in manifest['cases']:
  for k in ('point','cache','labels'):add(row[k])
 for r in previous['bindings'].values():add(r)
 qfile=P1/'SBC_P1_pcap_continuation_execution_request_mt93wz_v1.json';add(dict(rec(qfile),path=previous['control_paths'][0]))
 for n in ('completion.json','events.jsonl'):add(dict(rec(P1/'post_CUDA_freeze_audit_v1/downloaded'/n),path=previous['output']+'/'+n))
 for remote in previous['control_paths'][1:]:add(dict(rec(P1/'CUDA_execution_attempt_v1'/Path(remote).name),path=remote))
 install=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_D1_FC780_20261128_v1')
 output='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_R_D_FC780_mt93wz_v1'
 local=dict(worker=HERE/'sbc_R_D_training_entry_v1.py',core=HERE/'sbc_fc_training_core_v1.py',adapter=BASE/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py',
  contract=HERE/'D1_shared_contract_v1.json',order=HERE/'D1_shared_order_v1.json',initial=HERE/'D1_shared_initial_state_v1.json',
  assets=HERE/'D1_training_asset_manifest_v1.json',lambdas=HERE/'D1_shared_lambda_freeze_v1.json',group_budget=HERE/'D1_matrix_budget_v1.json')
 sources={k:rec(p) for k,p in local.items()};bindings={k:dict(r,path=str(install/Path(r['path']).name)) for k,r in sources.items()}
 bindings.update({k:previous['bindings'][k] for k in ('native','constructor','capture','loss','launcher')})
 parent=copy.deepcopy(previous['parent'])
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][k]=output+'/'+k
 q=dict(schema='bcsp-sbc-R-D-FC780-training-v1',status='LOCAL_DRAFT_PENDING_READONLY_SERVER_CHECK',execution_authorized=False,
  arm='R',fold='D',refinement_seed=2026112807,counts=dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0,exposures=6240,dropped_positions=60),
  parent=parent,identity=previous['identity'],resources=previous['resources'],checkpoint=previous['checkpoint'],chamfer=previous['chamfer'],
  bindings=bindings,reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())],install_root=str(install),output=output,
  control_paths=[str(install/n) for n in ('SBC_R_D_FC780_execution_request_mt93wz_v1.json','R_D_authorization_v1.json','R_D_runtime_v1.json')],
  expected_outputs=['initial-FC-state.pth','ckpt-last.pth','events.jsonl','completion.json'],expected_failure_file='failure.json',
  checkpoint_policy=dict(final_step=780,no_best_selection=True,no_development_access=True,save_initial_FC_optimizer_RNG=True,final_full_model_and_FC_optimizer=True),
  shared_matrix=dict(arms=['R','H','B','S'],order='R then H then B then S; freeze each arm before next request',updates_each=780,total_updates=3120,
   batch_size=8,epochs=20,exposures_each=6240,drops_each=60,trainable_parameters=442976,group_budget=load(HERE/'D1_matrix_budget_v1.json')),
  common_start=dict(initial=load(HERE/'D1_shared_initial_state_v1.json'),lambda_freeze=load(HERE/'D1_shared_lambda_freeze_v1.json'),
    starting_RNG='Exact admitted fingerprint is binding, not merely same seed; fresh optimizer must preserve it.',R_coefficient=0.,future_H_B_S_requests_separately_authorized=True),
  evidence=dict(CPU=rec(HERE/'CPU_validation_v1/receipt_v1.json'),amended_P1_audit=rec(P1/'post_CUDA_freeze_audit_v1/formal_post_CUDA_freeze_receipt_v1.json'),
   admitted_lambda=rec(P1/'post_CUDA_freeze_audit_v1/P1_admitted_lambda_freeze_v1.json'),shared_contract=rec(HERE/'D1_shared_contract_v1.json')),
  execution_policy=dict(separate_install_authorization=True,separate_exact_hash_training_authorization=True,maximum_attempts=1,automatic_retry=False,resume=False,
   no_GPU_preflight_repeat=True,controls_must_be_fresh=True,output_must_be_absent=True,evaluation=False,BNCal=False,
   complete_matrix_time_budget_must_fit_before_first_start=True,GPU_reservation_is_not_implied_by_readiness_snapshot=True))
 assert len(manifest['cases'])==315 and len(sources)==9
 save('R_D_local_candidate_v1.json',q);save('R_D_future_payload_sources_v1.json',dict(sources=sources,new_install_files_without_request=9))
 print(json.dumps(dict(status=q['status'],reused_assets=len(refs),new_files_with_request=10,train_cases=315)))
if __name__=='__main__':main()
