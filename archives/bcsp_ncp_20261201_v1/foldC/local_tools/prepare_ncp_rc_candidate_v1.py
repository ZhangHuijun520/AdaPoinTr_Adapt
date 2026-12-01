from pathlib import Path
import json,hashlib,shutil,ast
R=Path(__file__).resolve().parent.parent;T=R/'outputs/bcsp_ncp_p0_20261130_v2/training_preparation_v1';O=T/'r_c_final_preparation_v1';P=O/'payload_v1';P.mkdir(exist_ok=False)
old=json.loads((R/'outputs/bcsp_sbc_20261128_v2/c1_training_preparation_v1/SBC_R_C_FC780_execution_request_vtsubp_v1.json').read_bytes());rq=json.loads((T/'reference550_materialization_preparation_v1/pending_request_v1/NCP_reference550_execution_request_v1.json').read_bytes())
root='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_ncp_R_C_FC780_o1g2ql_20261130_v1';out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/NCP_R_C_FC780_o1g2ql_20261130_v1';payload=[]
def rec(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def save(p,x):
 with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
def mapped(p,name=None):
 dst=P/(name or p.name);shutil.copyfile(p,dst);r=rec(dst);r['path']=root+'/'+dst.name;payload.append(dict(local=str(dst),remote=r['path'],bytes=r['bytes'],sha256=r['sha256']));return r
sbc=R/'outputs/bcsp_sbc_20261128_v2';ncp=T.parent;A=T/'reference550_materialization_preparation_v1/post_materialization_freeze_audit_v1'
files=dict(worker=O/'ncp_R_C_training_entry_v1.py',data=O/'ncp_training_data_v1.py',core=T/'ncp_training_core_v1.py',gate=T/'ncp_training_entry_contract_v1.py',loss_adapter=T/'ncp_training_loss_adapter_v1.py',reference_binding=ncp/'p1_isolated_cpu_v1/ncp_reference_binding_v1.py',ncp_loss=ncp/'p1_isolated_cpu_v1/ncp_loss_v1.py',native=R/'outputs/bcsp_oasg_20261124_v1/skullfix_prediction_v2/oasg_sf_native_v2.py',constructor=sbc/'c1_materialization_preparation_v1/sbc_C_constructor_adapter_v1.py',capture=sbc/'p0c_remaining300_preparation_v1/bcsp_sbc_fc_capture_v3.py',adapter=sbc/'p1_isolated_cpu_v1/bcsp_sbc_train_adapter_v1.py',loss=sbc/'p1_calibration_amendment_v1/bcsp_sbc_loss_pcap_v2.py',launcher=sbc/'p1_calibration_preparation_v1/sbc_p1_launcher_v1.py',contract=sbc/'c1_training_preparation_v1/C1_shared_contract_v1.json',order=sbc/'c1_training_preparation_v1/C1_shared_order_v1.json',initial=sbc/'c1_training_preparation_v1/C1_shared_initial_state_v1.json',initial_rng=Path('E:/ResearchBackups/AdaPoinTr/BCSP_SBC/2026-11-29_key_checkpoints_v1/SBC_R_C_initial_FC_rng.pth'),manifest=T/'reference550_materialization_preparation_v1/NCP_reference550_full630_binding_manifest_v1.json',reference_index=A/'audited_reference_index630_v1.json',reference_audit=A/'formal_materialization_freeze_receipt_v1.json')
bindings={k:mapped(p) for k,p in files.items()}
group=dict(status='FROZEN_STAGED_MATRIX_NOT_EXECUTION_AUTHORIZATION',GPU_reserved_seconds=21600,user_GPU_reservation_confirmed=True,confirmation='User confirmed same o1g2ql GPU at least6 hours cumulative before2026-12-02 23:59 Asia/Shanghai, split sessions allowed; reference preparation separate.',GPU_UUID=rq['identity']['gpu_uuid'],total_remaining_seconds=72000,deadline_UTC='2026-12-02T15:59:00+00:00',required_group_free_bytes=20132659200,foldD_requires_C_archive_hash_verification_and_authorized_cleanup_receipt=True,archive_policy=json.loads((T/'staged_archive_peak_storage_plan_v1.json').read_bytes()),GPU_training_and_prediction_budget_seconds=21600,per_arm_wall_seconds=1800,per_fold=dict(training=7200,prediction=3600,CPU_score=7200,archive=3600,audit_reserve=14400),fold_order=['C','D'],arm_order=['R','S','K','T'],old32GiB_record_unchanged=True)
gp=O/'NCP_staged_group_budget_v2.json';save(gp,group);bindings['group_budget']=mapped(gp)
parent=old['parent'];parent['identity']=rq['identity'];parent['environment']=dict(rq['environment'],CUDA_VISIBLE_DEVICES=rq['identity']['gpu_uuid']);parent['site_packages']=rq['site_packages']
for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][k]=out+'/'+k
m=json.loads(files['manifest'].read_bytes());idx=json.loads(files['reference_index'].read_bytes());reuse=[]
def walk(x):
 if isinstance(x,dict):
  if all(k in x for k in ('path','bytes','sha256')):reuse.append({k:x[k] for k in ('path','bytes','sha256')})
  else:
   for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
for k in ('dependencies','provider','implementation','parent_scope','static_config','p2_support','initialization'):walk(parent[k])
walk(old['checkpoint']);walk(old['chamfer']);walk(rq['dependencies'][:17]);walk(rq['manifest'])
for f in ('C','D'):
 for r in m['folds'][f]['cases'].values():walk(r['input'])
 for r in idx['folds'][f]['cases'].values():walk(r['file'])
 walk(m['folds'][f]['N_FC'])
raw=dict(path=rq['output']+'/reference_index630.json',**idx['derived_from']);raw.pop('name');walk(raw)
reuse=list({r['path']:r for r in reuse}.values())
counts=dict(full_forward=0,FC_forward=780,loss=780,backward=780,optimizer_step=780,autograd_grad=0,exposures=6240,dropped_positions=60)
q=dict(schema='bcsp-ncp-R-C-FC780-training-v1',status='AWAITING_EXPLICIT_USER_AUTHORIZATION',execution_authorized=False,arm='R',fold='C',mother_seed=2026112101,refinement_seed=2026112807,lambda_band=.00398726344172444,lambda_NCP=.09999999403953552,counts=counts,identity=rq['identity'],resources=old['resources'],checkpoint=old['checkpoint'],chamfer=old['chamfer'],install_root=root,output=out,control_paths=[root+'/NCP_R_C_FC780_execution_request_v1.json',root+'/R_C_authorization_once_v1.json',root+'/R_C_runtime_once_v1.json'],bindings=bindings,reused_assets=reuse,parent=parent,raw_reference_index=raw,expected_outputs=['initial-FC-state.pth','ckpt-last.pth','events.jsonl','completion.json'],expected_failure_file='failure.json',execution_policy=dict(single_attempt=True,automatic_retry=False,resume=False,stop_on_error=True,installation_separately_authorized=True,exact_hash_training_separately_authorized=True,evaluation=False,BNCal=False,full_model_forward=0,other_arms_not_authorized=True,group_revalidation_required_before_launch=True,foldD_blocked_until_C_archive_and_cleanup=True),initialization='Frozen full mother state plus frozen saved FC/RNG bytes; verify actual full fingerprint; no regenerated seed stream as authority',reference_policy='Audited630 index; bothfold315; exact input and target/mask bytes; zero teacher recomputation during training',device_limitations=['Historical mother/SBC fingerprint and new FC/loss CUDA admission were produced in different runs; current o1g2ql GPU/driver is bound.','CUDA evidence covers frozen-cache FC/loss graph, not a new full-Mamba forward.','CPU artificial contracts do not establish training success or scientific effectiveness.'],readiness=dict(status='PENDING_FRESH_WHOLE_GROUP_READONLY_RECHECK'),transport_not_yet_frozen=True)
# Eliminate unrelated legacy training/output metadata from the native dependency carrier.
keep=['identity','project','model_root','site_packages','environment','dependencies','provider','implementation','module_names','parent_scope','static_config','p2_support','initialization']
q['parent']={k:parent[k] for k in keep}
save(O/'R_C_candidate_request_v1.json',q);save(O/'candidate_payload_sources_v1.json',dict(files=payload,root=root,output=out,reused_assets=reuse))
print(json.dumps(dict(files=len(payload),reused=len(reuse),bytes=sum(r['bytes'] for r in payload))))
