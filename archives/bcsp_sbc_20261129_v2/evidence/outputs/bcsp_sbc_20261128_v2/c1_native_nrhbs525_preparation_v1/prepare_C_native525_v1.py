"""Prepare C-fold isolated Native525 scope and candidate; no remote operations."""
from pathlib import Path,PurePosixPath
import copy,hashlib,json
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;OLD=BASE/'native_nrhbs525_preparation_v1'
def load(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return dict(path=str(p.resolve()),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(n,v):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write('\n')
def main():
 import numpy as np
 arms=['N','R','H','B','S'];folders=dict(R='c1_training_preparation_v1',H='c1_h_c_preparation_v1',B='c1_b_c_preparation_v1',S='c1_s_c_preparation_v1')
 training={};audits={};state={};counts={};requests={}
 for arm,folder in folders.items():
  d=BASE/folder;f=d/'post_training_freeze_audit_v1'
  for r in load(f/'evidence_sha256_index_v1.json')['files']:assert rec(Path(r['path']))==r
  a=load(f/'formal_post_training_freeze_receipt_v1.json');assert a['status']=='FORMAL_READONLY_'+arm+'_C_FC780_TRAINING_FREEZE_AUDIT_PASS'
  q=load(d/('SBC_'+arm+'_C_FC780_execution_request_vtsubp_v1.json'));assert rec(d/('SBC_'+arm+'_C_FC780_execution_request_vtsubp_v1.json'))['sha256']==a['request_sha256']
  c=load(f/'downloaded/completion.json');assert c['arm']==arm and c['counts']['optimizer_step']==780
  training[arm]=dict(checkpoint=a['measured_final_checkpoint'],audit=rec(f/'formal_post_training_freeze_receipt_v1.json'),counts=c['counts'])
  audits[arm]=training[arm]['audit'];state[arm]=hashlib.sha256(json.dumps(c['after']['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest();counts[arm]=c['counts'];requests[arm]=a['request_sha256']
 q=load(BASE/'c1_s_c_preparation_v1/SBC_S_C_FC780_execution_request_vtsubp_v1.json')
 pair=BASE/'c1_s_c_preparation_v1/post_training_freeze_audit_v1/R_C_H_C_B_C_S_C_pairing_verification_v1.json';pairing=load(pair)
 assert pairing['status']=='FORMAL_R_C_H_C_B_C_S_C_FC780_PAIRING_VERIFICATION_PASS' and set(pairing['prior_frozen_evidence'])=={'R','H','B'}
 matrix=dict(status='FORMAL_R_H_B_S_FOLD_C_FC780_TRAINING_MATRIX_FREEZE_PASS',fold='C',arms=training,counts={k:sum(v[k] for v in counts.values()) for k in counts['R']},identical_B_S_band_coefficient=0.00398726344172444,prediction_authorized=False,pairing=rec(pair),same_initial_RNG_order_counts_verified=True,limitations=['C mother training used a historical device;all four FC780 arms used the same current GPU.','Finite gradient nondeterminism remains disclosed.'])
 save('C1_four_arm_training_matrix_freeze_receipt_v1.json',matrix)
 initial=load(BASE/'c1_training_preparation_v1/C1_shared_initial_state_v1.json');state['N']=hashlib.sha256(json.dumps(initial['model_fingerprint_before_FC_unfreeze']['state'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 frozen=Path('outputs/cranial_bcsp_scq_foldC_training_preparation_20261113_v1/candidate_payload');fold=load(frozen/'fold_binding.json')['folds']['C'];manifest={r['case_id']:r for r in map(json.loads,(frozen/'manifest_8192.jsonl').read_text().splitlines())};ids=fold['dev_case_ids']
 assert len(ids)==len(set(ids))==105 and len(fold['dev_sources'])==21 and not set(ids)&set(fold['train_case_ids'])
 points=Path('outputs/cranial_bcsp_geov1_20261024/real_data_qc_v1')
 inputs=[]
 for cid in ids:
  r=manifest[cid];p=points/r['point_path'];b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256']
  with np.load(p,allow_pickle=False) as z:x=z['partial'].copy()
  assert x.shape==(8192,3) and x.dtype==np.float32 and np.isfinite(x).all() and r['normalization_source']=='defective_bbox'
  inputs.append(dict(case_id=cid,source_id=r['source_id'],input=dict(path=str(PurePosixPath(q['parent']['data_root'])/r['point_path']),bytes=len(b),sha256=r['sha256']),partial_array_sha256=hashlib.sha256(x.tobytes()).hexdigest(),normalization=r['normalization'],n_input=8192))
 root='/home/jovyan/adapointr_work/PoinTr/third_party/bcsp_sbc_C1_native525_20261129_v1';out='/home/jovyan/adapointr_work/PoinTr/logs/cranial_bcsp_fullmamba/SBC_NRHBS_C_native525_vtsubp_v1'
 count=dict(forward=525,loss=0,backward=0,optimizer_steps=0,BNCal=0,warmup=0,TTA=0,scoring=0,extra_FC_replay=0)
 checkpoints=dict(N=q['checkpoint'],**{a:training[a]['checkpoint'] for a in arms[1:]})
 scope=dict(status='FOLD_C_NATIVE525_SCOPE_FROZEN_PENDING_CPU_AND_READINESS',fold='C',arms=arms,cases_per_arm=105,sources=21,input_points=8192,output_points=8192,coarse_points=256,children=32,batch_size=1,eval=True,FP32=True,AMP=False,TF32=False,donor_seed=2026112101,head_seed=2026112402,refinement_seed=2026112807,counts=count,full_state_map_sha256=state,training_audits=audits,training_matrix=rec(HERE/'C1_four_arm_training_matrix_freeze_receipt_v1.json'),training_counts=counts,training_request_sha256=requests,checkpoints=checkpoints,case_ids=ids,inputs=inputs,input_root=q['parent']['data_root'],schedule=[dict(index=i*105+j+1,arm=a,case_id=c) for i,a in enumerate(arms) for j,c in enumerate(ids)],historical_N_reference=rec(Path('outputs/bcsp_oasg_20261124_v1/p7_ba_c_v1/P7_BA_C_formal_post_prediction_freeze_receipt_v1.json')),N_historical_and_common_Q_identity=load(OLD/'SBC_NRHBS_D_native525_scope_v2.json')['N_historical_and_common_Q_identity'],planned_install_root=root,planned_output=out,whole_matrix_budget=q['shared_matrix']['group_budget'],execution_authorized=False)
 save('SBC_NRHBS_C_native525_scope_v1.json',scope)
 parent=copy.deepcopy(q['parent']);resources=dict(q['resources'],wall_seconds=3600);parent.update(identity=q['identity'],data_root=scope['input_root'],output=out,resources=resources)
 for k in ('TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR','TRITON_CACHE_DIR','HF_HOME'):parent['environment'][k]=out+'/'+k
 sources={k:rec(HERE/n) for k,n in dict(worker='sbc_C_native525_v1.py',scope='SBC_NRHBS_C_native525_scope_v1.json',matrix='C1_four_arm_training_matrix_freeze_receipt_v1.json').items()}
 bindings={k:q['bindings'][k] for k in ('native','constructor','capture','launcher')}
 for k,r in sources.items():bindings[k]=dict(r,path=root+'/'+Path(r['path']).name)
 refs={}
 def add(r):
  v={k:r[k] for k in ('bytes','sha256')};assert r['path'] not in refs or refs[r['path']]==v;refs[r['path']]=v
 records=parent['dependencies']+parent['provider']+list(parent['implementation'].values())+[parent[k] for k in ('parent_scope','static_config','fold','point_manifest','p2_support')]
 records += [r for r in q['reused_assets'] if r['path'].startswith(parent['model_root']+'/')]+[bindings[k] for k in ('native','constructor','capture','launcher')]+list(checkpoints.values())+[r['input'] for r in inputs]
 for r in records:add(r)
 candidate=dict(schema='bcsp-sbc-C-native525-v1',status='LOCAL_CANDIDATE_PENDING_CPU_P3_AND_READINESS',execution_authorized=False,fold='C',arms=arms,counts=count,parent=parent,identity=q['identity'],resources=resources,bindings=bindings,reused_assets=[dict(path=p,**r) for p,r in sorted(refs.items())],install_root=root,output=out,control_paths=[root+'/'+n for n in ('SBC_NRHBS_C_native525_execution_request_vtsubp_v1.json','Native525_C_authorization_v1.json','Native525_C_runtime_v1.json')],group_budget=scope['whole_matrix_budget'],evidence=dict(training_matrix=scope['training_matrix'],historical_N_reference=scope['historical_N_reference']),boundary=dict(retry=False,resume=False,training=False,scoring=False,warmup=False,GT_labels_A1_A2_access=False,extra_FC_replay=False),disclosures=['C seed2026112101 and C original constructor;D seed and D cases are not reused.','C mother was trained on a historical device;four FC arms use current same device. Original mother same-device condition is not claimed.','No repeated GPU preflight;CPU fixture checks do not establish actual CUDA or completion quality.','Only partial is loaded from original NPZ containers;no GT/EJ/training caches in inference.','Historical N reproduction and cross-arm common coarse/FC-input equivalence must be checked after prediction freeze;no tolerance-driven tuning.','Resource snapshots do not reserve GPU;installation and execution remain separately authorized.'])
 assert not any('/labels/' in r['path'] or '/SBC_C1_pilot' in r['path'] or '/SBC_C1_remaining' in r['path'] for r in candidate['reused_assets'])
 save('C1_Native525_local_candidate_v1.json',candidate);save('C1_Native525_payload_sources_v1.json',dict(sources=sources,new_files_with_request=4,reused_files=len(refs)))
 print(json.dumps(dict(status='C1_NATIVE525_LOCAL_CANDIDATE_READY_FOR_CPU',reused_files=len(refs),new_files=4,forwards=0)))
if __name__=='__main__':main()
