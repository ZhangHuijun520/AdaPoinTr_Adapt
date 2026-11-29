"""Freeze C FC780 request, retaining shared formulas/lambda; no remote execution."""
from pathlib import Path,PurePosixPath
import ast,copy,hashlib,importlib.util,json
D=Path(__file__).resolve().parent;B=D.parent;C=B/'c1_materialization_preparation_v1';OLD=B/'d1_training_preparation_v1'
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=sha(b))
def put(n,v):
 with (D/n).open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def module(n,p):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
 cpu_path=D/'CPU_validation_v1/receipt_v1.json';cpu=load(cpu_path);assert cpu['status']=='CPU_TRAINING_CONTRACT_PASS_ARTIFICIAL_ONLY_NO_REAL_TRAINING' and len(cpu['checks'])==10 and all(r['status']=='PASS' for r in cpu['checks']) and cpu['CUDA_calls']==0
 for r in cpu['sources']:assert rec(Path(r['path']))==r
 cq=load(C/'remaining300_preparation_v1/SBC_C1_remaining300_execution_request_vtsubp_v1.json');oldq=load(OLD/'SBC_R_D_FC780_execution_request_mt93wz_v1.json')
 contract=load(D/'C1_shared_contract_v1.json');order=load(D/'C1_shared_order_v1.json');initial=load(D/'C1_shared_initial_state_v1.json');assets=load(D/'C1_training_asset_manifest_v1.json');lambdas=load(D/'C1_shared_lambda_freeze_v1.json');budget=load(D/'C1_matrix_budget_v1.json')
 assert (D/'C1_shared_lambda_freeze_v1.json').read_bytes()==(OLD/'D1_shared_lambda_freeze_v1.json').read_bytes()
 core=module('C1_core',D/'sbc_fc_training_core_v1.py');core.validate_order(order)
 assert len(initial['common_FC_tensor_sha256'])==4 and initial['model_seed']==2026112101 and not any(initial['model_fingerprint_before_FC_unfreeze']['requires_grad'].values())
 assert initial['mother']['sha256']==cq['checkpoint']['sha256']=='d75ea771d69b05484917f2464c1e3785f79efefdafe80f9b4cf56c008f8a6022'
 assert order['permutations_20x315']==load(OLD/'D1_shared_order_v1.json')['permutations_20x315'] and order['canonical_case_ids']!=load(OLD/'D1_shared_order_v1.json')['canonical_case_ids']
 root=PurePosixPath('/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_FC780_20261129_v1');out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_R_C_FC780_vtsubp_v1'
 local={k:D/name for k,name in [('worker','sbc_R_C_training_entry_v1.py'),('core','sbc_fc_training_core_v1.py'),('adapter','bcsp_sbc_train_adapter_v1.py'),('loss','bcsp_sbc_loss_pcap_v2.py'),('contract','C1_shared_contract_v1.json'),('order','C1_shared_order_v1.json'),('initial','C1_shared_initial_state_v1.json'),('assets','C1_training_asset_manifest_v1.json'),('lambdas','C1_shared_lambda_freeze_v1.json'),('group_budget','C1_matrix_budget_v1.json')]}
 for p in local.values():
  if p.suffix=='.py':ast.parse(p.read_bytes())
 sources={k:rec(p) for k,p in local.items()};bindings={k:dict(r,path=str(root/Path(r['path']).name)) for k,r in sources.items()}
 bindings.update({k:cq['bindings'][k] for k in ('native','constructor','capture','launcher')})
 refs={r['path']:r for r in cq['reused_assets']}
 def add(r):
  r={k:r[k] for k in ('path','bytes','sha256')}
  if r['path'] in refs:assert refs[r['path']]==r
  refs[r['path']]=r
 for row in assets['cases']:
  for key in ('cache','point','labels'):add(row[key])
 for key in ('native','constructor','capture','launcher'):add(bindings[key])
 add(oldq['chamfer'])
 parent=copy.deepcopy(cq['parent'])
 for key in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][key]=out+'/'+key
 q=dict(schema='bcsp-sbc-R-C-FC780-training-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,arm='R',fold='C',mother_seed=2026112101,refinement_seed=2026112807,counts=copy.deepcopy(oldq['counts']),parent=parent,identity=cq['identity'],resources=cq['resources'],checkpoint=cq['checkpoint'],chamfer=oldq['chamfer'],bindings=bindings,reused_assets=sorted(refs.values(),key=lambda r:r['path']),install_root=str(root),output=out,control_paths=[str(root/name) for name in ('SBC_R_C_FC780_execution_request_vtsubp_v1.json','R_C_authorization_v1.json','R_C_runtime_v1.json')],expected_outputs=oldq['expected_outputs'],expected_failure_file=oldq['expected_failure_file'],checkpoint_policy=oldq['checkpoint_policy'],shared_matrix=copy.deepcopy(oldq['shared_matrix']),common_start=dict(initial=initial,lambda_freeze=lambdas,starting_RNG='Exact actual C collection fingerprint is binding; same integer seed alone is insufficient. Raw CUDA RNG bytes are saved at separately authorized R_C startup before first update.',R_coefficient=0.,future_H_B_S_requests_separately_authorized=True),evidence=dict(CPU=rec(cpu_path),C_full315_audit=contract['C_collection_audit'],shared_contract=rec(D/'C1_shared_contract_v1.json'),shared_FC_CPU_archive=rec(D/'C1_common_FC_CPU_state_v1.pth'),original_D_P1_audit=contract['P1_audit'],original_lambda_freeze=rec(OLD/'D1_shared_lambda_freeze_v1.json')),execution_policy=copy.deepcopy(oldq['execution_policy']),readiness=dict(status='PENDING_FRESH_SERVER_READONLY_REVALIDATION',identity_GPU_assets_and_targets_required=True,whole_matrix_time_and_storage_required=True,same_GPU_group_window_confirmation_required=True,window_confirmation_available=False),device_provenance='Current target vtsubp/4090D/550.107.02 inherited from audited C collection; historical C donor and D P1 used other GPU/driver. No new CUDA preflight performed or claimed.',historical_parent_metadata_note='parent is only the unchanged dependency/native-loader carrier; its legacy D run/counts/order fields do not define C FC training. C identity, donor, assets, seeds and780-step contract are bound at top level and in shared files.')
 q['shared_matrix']['group_budget']=budget;q['execution_policy']['complete_matrix_time_budget_must_fit_before_first_start']=True
 q['qualification']='Local shared initial/order/lambda and10 CPU checks pass; current server dependency existence/hash, resources, targets and group window remain unverified. Request alone does not authorize installation or training.'
 entry=module('C1_RC_validator',D/'sbc_R_C_training_entry_v1.py');entry.validate(q,contract,order,assets)
 check=dict(status='R_C_LOCAL_P3_PASS_PENDING_FRESH_SERVER_READINESS',review_type='Bounded local source/CPU/evidence review, not external independent review',CPU=rec(cpu_path),worker=sources['worker'],shared_contract=rec(D/'C1_shared_contract_v1.json'),initial=rec(D/'C1_shared_initial_state_v1.json'),order=rec(D/'C1_shared_order_v1.json'),lambda_freeze=rec(D/'C1_shared_lambda_freeze_v1.json'),checks=['315 audited C training caches/points/labels verified locally; no C development inputs.', 'C mother full state map and4 FC tensors verified against real CPU checkpoint; actual C start RNG fingerprint frozen.','20 numeric permutations reused exactly; all780 C batch contents and20 dropped triplets rebound and validated.','Per-batch content hashes bind case/source/cache/H/Q/GT/label; altered fold,seed or batch key rejected.','Only4 FC tensors442976 trainable; whole eval, original L0, AdamW3e-5,clip10,780 updates unchanged.','Lambda bytes exactly equal D frozen coefficients; no C recalibration or selection by training loss.','10 CPU checks use real FC and AdamW on artificial data, plus partial-failure counters and ceiling; no actual full model or GPU forward.','Monitor joins before completion; first actual R_C must save initial FC/optimizer/raw RNG then pass exact common fingerprint.'],limitations=['No fresh server readiness or group GPU-window confirmation in this preparation.','CUDA RNG bytes are not synthesized on CPU; actual bytes saved at authorized startup.','Device continuity original condition not met; cross-device provenance retained.','GPU optimizer/update behavior for this C entry is not established by CPU tests.'],server_writes=0,training_authorized=False)
 # Avoid a Python reserved keyword in structured output construction.
 review_name='P3_R_C_local_preparation_review_v1.json';put(review_name,check);q['evidence']['P3']=rec(D/review_name)
 qp=D/'SBC_R_C_FC780_execution_request_vtsubp_v1.json';put(qp.name,q);qr=rec(qp);assert qr['bytes']<=2097152
 with Path(str(qp)+'.sha256').open('x',encoding='ascii') as f:f.write(qr['sha256']+'  '+qp.name+'\n')
 files=[dict(local=r,target=bindings[k]['path']) for k,r in sources.items()]+[dict(local=qr,target=q['control_paths'][0])];assert len(files)==11
 put('R_C_future_payload_sources_v1.json',dict(status='PLAN_ONLY_NOT_TRANSPORT_OR_INSTALLATION_MAPPING',sources=sources,files=files,new_directories=[str(root)],new_files=11,reused_asset_count=len(refs),checkpoint_or_cache_repackaging=False,installation_authorized=False,training_authorized=False))
 receipt=dict(status='C1_SHARED_CONTRACT_AND_R_C_PENDING_REQUEST_FROZEN',request=qr,P3=rec(D/review_name),train_cases=315,trainable_FC_tensors=4,trainable_parameters=442976,counts=q['counts'],common_start_RNG_sha256=initial['starting_RNG_sha256'],lambda_H=lambdas['coefficients']['lambda_H']['value'],lambda_band=lambdas['coefficients']['lambda_band']['value'],lambda_recalibrated=False,new_install_files_with_request=11,reused_assets=len(refs),fresh_readiness_required=True,GPU_group_window_confirmation_required=True,transport_created=False,server_writes=0,actual_training_authorized=False)
 put('R_C_request_freeze_receipt_v1.json',receipt)
 put('C1_shared_request_evidence_sha256_index_v1.json',dict(files=[rec(p) for p in sorted(D.rglob('*')) if p.is_file()],self_included=False))
 for r in load(D/'C1_shared_request_evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
 print(json.dumps(receipt,ensure_ascii=True))
if __name__=='__main__':main()
